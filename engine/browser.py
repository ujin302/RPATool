# engine/browser.py
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class BrowserEngine:
    def __init__(self):
        self.driver = None

    def open_browser(self, url):
        try:
            if self.driver:
                self.close_browser()

            options = Options()
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            
            self.driver = webdriver.Chrome(options=options)
            
            if not url.startswith("http"):
                url = "https://" + url

            self.driver.get(url)
            time.sleep(1)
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
        except:
            pass

    # --- UI 추출 (Recorder) 관련 핵심 로직 ---

    def inject_recorder_script(self):
        if not self.driver: return
        try:
            script = """
            if (!window.rpa_injected) {
                window.capturedSelector = null;
                window.rpa_injected = true;

                const style = document.createElement('style');
                style.id = 'rpa-style';
                style.innerHTML = '.rpa-hover { outline: 2px solid #ff4757 !important; box-shadow: 0 0 10px rgba(255, 71, 87, 0.5) !important; cursor: crosshair !important; }';
                document.head.appendChild(style);

                // inject_recorder_script 내 getOptimalSelector 함수 수정
                function getOptimalSelector(el) {
                    if (!(el instanceof Element)) return;
                    
                    // 1. input 태그라면 name 속성이 가장 정확한 경우가 많음
                    if (el.tagName === 'INPUT' && el.getAttribute('name')) {
                        return `input[name='${el.getAttribute('name')}']`;
                    }

                    // 2. ID 사용 (단, 동적 ID 방지를 위해 숫자로만 된 것은 제외)
                    if (el.id && !/^\d/.test(el.id)) {
                        return '#' + el.id;
                    }

                    // 3. 부모 경로 추적
                    const path = [];
                    while (el.nodeType === Node.ELEMENT_NODE) {
                        let selector = el.nodeName.toLowerCase();
                        if (el.id && !/^\d/.test(el.id)) {
                            selector += '#' + el.id;
                            path.unshift(selector);
                            break;
                        } else {
                            let sib = el, nth = 1;
                            while (sib = sib.previousElementSibling) {
                                if (sib.nodeName.toLowerCase() == selector) nth++;
                            }
                            selector += ":nth-of-type(" + nth + ")";
                        }
                        path.unshift(selector);
                        el = el.parentNode;
                    }
                    return path.join(" > ");
                }

                document.addEventListener('mouseover', e => e.target.classList.add('rpa-hover'), true);
                document.addEventListener('mouseout', e => e.target.classList.remove('rpa-hover'), true);

                document.addEventListener('click', function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    
                    // 정밀한 셀렉터 추출 호출
                    window.capturedSelector = getOptimalSelector(e.target);
                    
                    document.querySelectorAll('.rpa-hover').forEach(i => i.classList.remove('rpa-hover'));
                }, true);
            }
            """
            self.driver.execute_script(script)
        except Exception as e:
            print(f"스크립트 주입 오류: {e}")

    def check_captured_value(self):
        """브라우저에서 캡처된 셀렉터 값이 있는지 확인"""
        if not self.driver: return None
        try:
            val = self.driver.execute_script("return window.capturedSelector;")
            if val:
                # 값을 읽어왔으면 브라우저 쪽 변수는 초기화
                self.driver.execute_script("window.capturedSelector = null;")
                return val
        except:
            return None
        return None

    def stop_recorder(self):
        """레코더 모드 해제 및 스타일 제거"""
        if not self.driver: return
        try:
            script = """
            const style = document.getElementById('rpa-style');
            if (style) style.remove();
            window.rpa_injected = false;
            // 리스너 제거는 복잡하므로 플래그로 제어하거나 새로고침 권장
            """
            self.driver.execute_script(script)
        except:
            pass

    # --- 기존 액티비티 로직 ---

    def click_element(self, selector):
        try:
            if not self.driver or not selector: return
            wait = WebDriverWait(self.driver, 5)
            element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
            element.click()
            print(f"✅ 클릭 성공: {selector}")
        except Exception as e:
            print(f"❌ 클릭 실패: {e}")

    def type_into(self, selector, text):
        try:
            if not self.driver or not selector: return
                
            wait = WebDriverWait(self.driver, 10)
            # 1. 요소가 존재할 때까지 대기
            element = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
            
            # 2. 강제로 화면 중앙으로 가져오기
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            time.sleep(0.5)

            # 3. 'Not Interactable' 해결을 위한 최후의 수단: 자바스크립트 직접 주입
            # 이 방식은 요소가 가려져 있어도 브라우저 내부 메모리 값에 직접 텍스트를 꽂아넣습니다.
            js_input = """
            var el = arguments[0];
            var val = arguments[1];
            el.value = val;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
            el.blur();
            el.focus();
            """
            self.driver.execute_script(js_input, element, text)
            
            # 4. (선택사항) 만약 사이트가 JS 입력을 막는다면 실제 키보드 입력 시뮬레이션 추가
            try:
                element.click()
                element.clear()
                element.send_keys(text)
            except:
                pass # JS 입력이 이미 성공했을 것이므로 실패해도 넘어감

            print(f"✅ 입력 성공: {text} -> {selector}")
            
        except Exception as e:
            print(f"❌ 입력 실패 ({selector}): {e}")
            
    