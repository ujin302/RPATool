from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# 원본
class BrowserEngineOrigin:
    def __init__(self):
        self.driver = None

    def launch_browser(self, url="https://www.google.com"):
        try:
            # 1. 이미 브라우저가 열려있다면 닫고 새로 시작 (선택 사항)
            if self.driver:
                self.close_browser()

            options = Options()
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_argument("--start-maximized")
            
            self.driver = webdriver.Chrome(options=options)
            
            # URL 보정 (http가 없으면 붙여줌)
            if not url.startswith("http"):
                url = "https://" + url

            self.driver.get(url)
            
            # 2. 페이지 로딩 대기 후 스크립트 주입
            time.sleep(1) 
            # self.inject_recorder_script()
            
            print(f"성공: {url} 접속 완료")
            return True
        except Exception as e:
            print(f"오류: 브라우저 실행 실패 - {e}")
            return False

    def close_browser(self):
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
                print("성공: 브라우저 종료")
        except:
            pass

    def inject_recorder_script(self):
        """요소 추출을 위한 JS 주입 (빨간 테두리 시각 효과 포함)"""
        if not self.driver: return
        try:
            script = """
            if (!window.rpa_injected) {
                window.capturedSelector = null;
                window.rpa_injected = true;
                
                // 1. 스타일 태그 추가 (하이라이트용 CSS)
                const style = document.createElement('style');
                style.id = 'rpa-style';
                style.innerHTML = '.rpa-hover { outline: 2px solid red !important; cursor: crosshair !important; }';
                document.head.appendChild(style);

                // 2. 마우스 오버 시 빨간 테두리 추가
                document.addEventListener('mouseover', function(e) {
                    e.target.classList.add('rpa-hover');
                }, true);

                // 3. 마우스 아웃 시 빨간 테두리 제거
                document.addEventListener('mouseout', function(e) {
                    e.target.classList.remove('rpa-hover');
                }, true);

                // 4. 클릭 시 셀렉터 추출
                document.addEventListener('click', function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    
                    let el = e.target;
                    let sel = el.tagName.toLowerCase();
                    if (el.id) {
                        sel = "#" + el.id;
                    } else if (el.className) {
                        // 클래스가 여러 개일 수 있으므로 공백을 점(.)으로 교체
                        let classes = Array.from(el.classList).filter(c => c !== 'rpa-hover').join('.');
                        if (classes) sel += "." + classes;
                    }
                    window.capturedSelector = sel;
                    
                    // 추출 후 시각 효과 제거
                    document.querySelectorAll('.rpa-hover').forEach(i => i.classList.remove('rpa-hover'));
                }, true);
            }
            """
            self.driver.execute_script(script)
        except Exception as e:
            print(f"스크립트 주입 오류: {e}")

    def check_captured_value(self):
        """주입된 JS 변수에서 값을 한 번 읽어옵니다."""
        if not self.driver: return None
        try:
            # 세션이 유효한지 체크
            _ = self.driver.window_handles
            val = self.driver.execute_script("return window.capturedSelector;")
            if val:
                self.driver.execute_script("window.capturedSelector = null;")
                return val
        except:
            return None
        return None
        
    def click_element(self, selector):
        """[액티비티: 클릭] 전달받은 셀렉터를 찾아 클릭합니다."""
        if not self.driver or not selector:
            print("⚠️ 오류: 브라우저가 열려있지 않거나 셀렉터가 없습니다.")
            return False
        
        try:
            # 요소가 나타날 때까지 최대 10초 대기 (Explicit Wait)
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
            )
            # 요소를 시각적으로 강조 (옵션)
            self.driver.execute_script("arguments[0].style.outline = '3px solid blue'", element)
            element.click()
            print(f"✅ 성공: '{selector}' 요소를 클릭했습니다.")
            return True
        except Exception as e:
            print(f"❌ 클릭 실패: {e}")
            return False
          
    def start_recording(self):
        """브라우저에서 사용자가 클릭한 요소의 셀렉터를 가져옵니다."""
        if not self.driver:
            return None
        
        print("기다리는 중... 브라우저에서 요소를 클릭하세요.")
        try:
            # 브라우저의 window.capturedSelector 값이 채워질 때까지 대기하거나 
            # 자바스크립트를 실행하여 값을 가져옵니다.
            script = "return window.capturedSelector;"
            
            # 선택될 때까지 반복해서 확인 (최대 30초)
            for _ in range(60): 
                selector = self.driver.execute_script(script)
                if selector:
                    # 값을 가져왔으면 브라우저 변수는 초기화
                    self.driver.execute_script("window.capturedSelector = null;")
                    return selector
                time.sleep(0.5)
        except Exception as e:
            print(f"추출 중 오류: {e}")
        return None
    
# engine/browser.py
class BrowserEngine:
    def __init__(self):
        self.driver = None

    # 액티비티들이 공통으로 호출할 '기능'들만 정의
    def open_browser(self, url):
        try:
            # 1. 이미 브라우저가 열려있다면 닫고 새로 시작 (선택 사항)
            if self.driver:
                self.close_browser()

            options = Options()
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimenttal_option("excludeSwitches", ["enable-automation"])
            options.add_experimenal_option("useAutomationExtension", False)
            
            self.driver = webdriver.Chrome(options=options)
            
            # 실행 후 webdriver 값을 null로 덮어쓰기
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            # URL 보정 (http가 없으면 붙여줌)
            if not url.startswith("http"):
                url = "https://" + url

            self.driver.get(url)
            
            # 2. 페이지 로딩 대기 후 스크립트 주입
            time.sleep(1)
            # self.inject_recorder_script()
            
            print(f"성공: {url} 접속 완료")
            return True
        except Exception as e:
            print(f"오류: 브라우저 실행 실패 - {e}")
            return False

    def close_browser(self):
        try:
            if self.driver:
                self.driver.quit()
                self.driver = None
                print("성공: 브라우저 종료")
        except:
            pass
    # Selector 추출
    def inject_recorder_script(self):
        if not self.driver: return
        try:
            script = """
            if (!window.rpa_injected) {
                window.capturedSelector = null;
                window.rpa_injected = true;
                
                // 마우스 오버 시 빨간 테두리 스타일 주입
                const style = document.createElement('style');
                style.innerHTML = '.rpa-highlight { outline: 2px solid red !important; }';
                document.head.appendChild(style);

                document.addEventListener('mouseover', e => e.target.classList.add('rpa-highlight'), true);
                document.addEventListener('mouseout', e => e.target.classList.remove('rpa-highlight'), true);
                
                document.addEventListener('click', function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    
                    let el = e.target;
                    let sel = el.tagName.toLowerCase();
                    if (el.id) sel = "#" + el.id;
                    else if (el.className) sel = "." + Array.from(el.classList).filter(c => c !== 'rpa-highlight').join('.');
                    
                    window.capturedSelector = sel;
                }, true);
            }
            """
            self.driver.execute_script(script)
        except Exception as e:
            print(f"스크립트 주입 실패: {e}")
    
    def stop_recorder(self):
        """브라우저의 모든 추출 모드와 빨간 테두리, 클릭 차단을 강제로 해제합니다."""
        try:
            if self.driver:
                script = """
                // 1. 빨간 테두리 및 CSS 클래스 강제 제거
                const style = document.getElementById('rpa-style');
                if (style) style.remove();
                
                document.querySelectorAll('*').forEach(el => {
                    el.style.outline = '';
                    el.classList.remove('rpa-highlight');
                });

                // 2. 가로채기용 리스너를 빈 함수로 덮어쓰거나 제거
                window.onclick = null;
                window.onmouseover = null;
                window.onmousedown = null;
                
                // 3. 캡처 데이터 초기화
                window.capturedSelector = null;
                
                console.log("✅ 레코더가 성공적으로 해제되었습니다.");
                """
                self.driver.execute_script(script)
        except Exception as e:
            print(f"⚠️ 레코더 중단 실패: {e}")
        
    def click_element(self, selector):
        """[액티비티: 클릭] 전달받은 셀렉터를 찾아 클릭합니다."""
        try:
            if not selector:
                print("⚠️ 오류: 브라우저가 열려있지 않거나 셀렉터가 없습니다.")
                return

            # 요소를 찾을 때까지 최대 5초 대기 (로딩 고려)
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC

            # 1. 요소가 나타날 때까지 대기
            wait = WebDriverWait(self.driver, 5)
            element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))

            # 2. 일반 클릭 시도
            try:
                element.click()
            except:
                # 3. 일반 클릭 실패 시 자바스크립트로 강제 클릭
                self.driver.execute_script("arguments[0].click();", element)
            
            print(f"✅ 성공: '{selector}' 요소를 클릭했습니다.")
        except Exception as e:
            print(f"❌ 클릭 실패: {e}")

    def check_element(self, selector):
        """
        특정 요소가 화면에 존재하는지 확인합니다.
        결과를 True 또는 False로 반환하여 변수에 저장할 수 있게 합니다.
        """
        try:
            if not selector:
                print("⚠️ [Check Element] 셀렉터가 비어있습니다.")
                return False

            # 너무 오래 기다리지 않도록 3초 정도만 대기하며 확인
            # 요소가 즉시 발견되면 바로 True를 반환합니다.
            wait = WebDriverWait(self.driver, 3)
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
            
            print(f"✅ [Check Element] 요소 발견: {selector}")
            return True

        except Exception:
            # 타임아웃이 발생하거나 요소를 찾지 못하면 False 반환
            print(f"🔍 [Check Element] 요소를 찾을 수 없음: {selector}")
            return False
        
    def check_captured_value(self):
        """주입된 JS 변수에서 값을 한 번 읽어옵니다."""
        if not self.driver: return None
        try:
            # 세션이 유효한지 체크
            _ = self.driver.window_handles
            val = self.driver.execute_script("return window.capturedSelector;")
            if val:
                self.driver.execute_script("window.capturedSelector = null;")
                return val
        except:
            return None
        return None
    
    def type_into(self, selector, text):
        try:
            if not selector or not text:
                print("⚠️ 오류: 셀렉터 또는 입력 내용이 없습니다.")
                return
                
            element = self.driver.find_element(By.CSS_SELECTOR, selector)
            element.clear()      # 기존 내용 지우기
            element.send_keys(text) # 새 내용 입력
            print(f"✅ 성공: '{selector}'에 '{text}' 입력 완료")
            time.sleep(1)
            return True
        except Exception as e:
            print(f"❌ 입력 실패: {e}")
            time.sleep(1)
            return False
