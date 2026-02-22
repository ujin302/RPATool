import sys
import time
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTreeWidget, QTreeWidgetItem,
                             QLabel, QLineEdit, QSplitter, QAbstractItemView, QVBoxLayout)
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGroupBox
from engine.browser import BrowserEngine

# 실행 시, 액티비티 함수 설정 Class
# class ActivityRunner:
#     """모든 액티비티 실행의 본체"""
#     @staticmethod
#     def run(action_name, value, engine):
#         # 액티비티 이름과 실행 함수 매핑 (딕셔너리)
#         # 새로운 액티비티가 추가되면 이 딕셔너리에 한 줄만 추가하면 끝!
#         registry = {
#             "🌐 Open Browser": lambda v: engine.open_browser(v),
#             "🖱️ Click Element": lambda v: engine.click(v),
#             "⌨️ Type Into": lambda v: engine.type_into(v),
#             "🌐 Close Browser": lambda v: engine.close_browser()
#         }
        
#         # 이름에 맞는 함수를 찾아 실행 (없으면 무시)
#         for key, func in registry.items():
#             if key in action_name:
#                 return func(value)

class ActivityRunner:
    @staticmethod
    def run(item, engine): # item 자체를 넘겨주는 게 가장 깔끔합니다.
        action_name = item.text(0)
        
        if "🌐 Open Browser" in action_name:
            engine.open_browser(item.text(1))
        elif "🖱️ Click Element" in action_name:
            engine.click_element(item.text(1))
        elif "⌨️ Type Into" in action_name:
            # 컬럼 1(Selector)과 컬럼 2(Text)를 모두 사용!
            engine.type_into(item.text(1), item.text(2))


# 셀렉터 입력창 + 추출 버튼이 결합된 공통 위젯
class SelectorWidget(QWidget):
    
    def __init__(self, label_text="Target Selector", capture_func=None):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5) # 간격 조절

        layout.addWidget(QLabel(f"<b>{label_text}</b>"))
        
        # 입력창
        self.input = QLineEdit()
        self.input.setPlaceholderText("추출 버튼을 눌러 요소를 선택하세요")
        self.input.setEnabled(False) # 직접 입력 방지 (원하면 True로 변경 가능)
        layout.addWidget(self.input)

        # 추출 버튼
        self.btn = QPushButton("🔍 요소 추출 시작")
        self.btn.setStyleSheet("""
            background-color: #e67e22; 
            color: white; 
            font-weight: bold; 
            padding: 5px;
        """)
        if capture_func:
            self.btn.clicked.connect(capture_func)
        layout.addWidget(self.btn)

# 라벨 + 텍스트 입력창이 결합된 공통 위젯
class InputWidget(QWidget):
    def __init__(self, label_text="Input Value", placeholder="내용을 입력하세요"):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5)

        layout.addWidget(QLabel(f"<b>{label_text}</b>"))
        
        self.input = QLineEdit()
        self.input.setPlaceholderText(placeholder)
        layout.addWidget(self.input)

# Main Class
class RPAMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 브라우저 엔진을 초기화하여 self.browser로 접근 가능하게 만듭니다.
        self.browser = BrowserEngine()
        
        # UI 초기화
        self.setWindowTitle("Gemini RPA Studio - 계층형 에디터")
        self.setGeometry(100, 100, 1200, 800)
        self.init_ui()
        # UI 트리 초기화: 트리의 아이템 선택이 바뀔 때 실행될 함수 연결
        self.tree.itemSelectionChanged.connect(self.on_item_selected)

    # UI 초기화 함수
    def init_ui(self):
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # --- 1. 왼쪽: 액티비티 바 (제어문 추가) ---
        activity_widget = QWidget() # input 위젯 같은 다양한 위젯들을 올려놓을 수 있는 사각형의 영역
        act_layout = QVBoxLayout(activity_widget) # 한 줄에 하나씩, 위에서 아래로 세로로 배열하는 데 사용
        act_layout.addWidget(QLabel("<b>📦 Activities</b>"))
        
        # 1.2 액티비티 생성
        # arr = [] / tuple = () / dictionary = {}
        # 브라우저 액티비티
        basic_actions = [("🌐 Open Browser", "#3498db"), ("🌐 Close Browser", "#0c324aff"), ("🖱️ Click Element", "#e67e22"), ("⌨️ Type Into", "#2ecc71")]
        # 제어문 (반복/분기) 액티비티
        control_actions = [("🔁 For Each Loop", "#f1c40f"), ("❓ If Condition", "#e74c3c")]

        for name, color in basic_actions + control_actions:
            btn = QPushButton(name)
            btn.setStyleSheet(f"background-color: {color}; color: white; padding: 10px; text-align: left; border-radius: 5px;")
            btn.clicked.connect(lambda ch, n=name: self.add_to_tree(n))
            act_layout.addWidget(btn) # 액티비티 창에 나열
        
        act_layout.addStretch() # btn 크기만큼 상단에서 떨어지기
        
        # 1.3 메인에 레이아웃 추가
        main_splitter.addWidget(activity_widget)

        # --- 2. 중앙: 워크플로우 트리 (핵심 변경 사항) ---
        workflow_widget = QWidget()
        # 2.1 워크플로우 레이아웃
        flow_layout = QVBoxLayout(workflow_widget) 
        flow_layout.addWidget(QLabel("<b>🚀 Workflow Hierarchy</b>"))
        
        self.tree = QTreeWidget() # 트리 형태
        self.tree.setHeaderLabels(["Sequence", "Target/Value"])
        self.tree.setColumnWidth(0, 250)
        # 항목을 마우스로 잡고 옮길 수 있게 설정
        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        
        flow_layout.addWidget(self.tree)
        
        # 2.2 실행 / 제거 버튼 레이아웃
        run_control = QHBoxLayout() 
        self.btn_run = QPushButton("▶ Run All")
        self.btn_run.setStyleSheet("background-color: #ffffff;")
        # ★ 이 줄이 반드시 있어야 버튼 클릭 시 함수가 실행됩니다!
        self.btn_run.clicked.connect(self.run_workflow)
        
        self.btn_delete = QPushButton("🗑️ Delete Selected")
        self.btn_delete.clicked.connect(self.delete_item)
        run_control.addWidget(self.btn_run)
        run_control.addWidget(self.btn_delete)
        flow_layout.addLayout(run_control)
        
        # 2.3 메인에 레이아웃 추가
        main_splitter.addWidget(workflow_widget)

        # --- 3. 오른쪽: 속성창 ---
        self.prop_widget = QWidget()
        prop_layout = QVBoxLayout(self.prop_widget)
        self.prop_widget.setStyleSheet("background-color: #f5f5f5; border-left: 1px solid #dcdcdc;")
        
        prop_layout.addWidget(QLabel("<b>🛠️ Properties</b>"))
        
        # init_ui 내부 속성창 구성
        # 3.1 Broswer 액티비티
        self.url_group = QWidget()
        url_lay = QVBoxLayout(self.url_group)
        
        # [속성 1] 텍스트 입력 부분
        self.url_text_set = InputWidget("URL 주소", "예: https://www.naver.com")
        self.url_text_input = self.url_text_set.input # 실제 QLineEdit 참조
        self.url_text_input.textChanged.connect(self.update_text_data)
        url_lay.addWidget(self.url_text_set)
        
        prop_layout.addWidget(self.url_group)
        self.url_group.hide()
        
        # 3.2 Click 액티비티
        self.click_group = QWidget()
        click_lay = QVBoxLayout(self.click_group)
        
        # [속성 1] 셀렉터 부분
        self.click_selector_set = SelectorWidget("Target Selector", self.capture_element_logic)
        self.click_selector_input = self.click_selector_set.input
        self.click_selector_input.textChanged.connect(self.update_selector_data)
        click_lay.addWidget(self.click_selector_set)

        prop_layout.addWidget(self.click_group)
        self.click_group.hide()
        
        # 3.3 Type Into 액티비티 설정
        self.type_group = QWidget()
        type_lay = QVBoxLayout(self.type_group)
        
        # [속성 1] 셀렉터 부분
        self.type_selector_set = SelectorWidget("Target Selector", self.capture_element_logic)
        self.type_selector_input = self.type_selector_set.input
        self.type_selector_input.textChanged.connect(self.update_type_data)
        type_lay.addWidget(self.type_selector_set)
        
        # [속성 2] 텍스트 입력 부분
        self.type_text_set = InputWidget("Input Text", "입력할 내용을 적으세요")
        self.type_text_input = self.type_text_set.input # 실제 QLineEdit 참조
        self.type_text_input.textChanged.connect(self.update_type_data)
        type_lay.addWidget(self.type_text_set)
        
        prop_layout.addWidget(self.type_group)
        self.type_group.hide()
        
        # 속성창 최종
        prop_layout.addStretch()
        main_splitter.addWidget(self.prop_widget)
        main_splitter.setSizes([200, 500, 300]) 
        self.setCentralWidget(main_splitter)
        
        # 하단에 상태 표시줄 추가
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("준비 완료")
        
        self.setCentralWidget(main_splitter)

    # 속성 패널 설정
    def on_item_selected(self):
        selected_items = self.tree.selectedItems()
        if not selected_items: return
        
        item = selected_items[0]
        action_name = item.text(0)
        
        # 모두 숨기고 해당되는 것만 표시
        self.url_group.hide()
        self.click_group.hide()
        self.type_group.hide()
            
        if "Open Browser" in action_name:
            self.url_group.show()
            self.url_text_input.setText(item.text(1))
        elif "Click Element" in action_name:
            self.click_group.show()
            self.click_selector_input.setText(item.text(1))
        elif "Type Into" in action_name:
            self.type_group.show()
            self.type_selector_input.setText(item.text(1)) # 셀렉터
            self.type_text_input.setText(item.text(2)) # 텍스트 값
    
    def update_selector_data(self, text):
        """셀렉터 입력창의 값이 바뀌면 트리의 1번 컬럼(Target) 업데이트"""
        curr = self.tree.currentItem()
        if not curr: return
        
        # Click Element나 Type Into일 때만 1번 컬럼에 셀렉터 저장
        if "Click Element" in curr.text(0) or "Type Into" in curr.text(0):
            curr.setText(1, text)
    
    # 속성 설정 반영: Open Browser
    def update_text_data(self, text):
        curr = self.tree.currentItem()
        if not curr: return
        
        if "Open Browser" in curr.text(0):
            curr.setText(1, text) # URL 저장
        elif "Type Into" in curr.text(0):
            # 이 함수를 호출한 위젯이 무엇인지에 따라 1번 혹은 2번 컬럼 업데이트
            if self.type_text_input.hasFocus():
                curr.setText(2, text) # 입력할 텍스트는 2번 컬럼
            elif self.type_selector_input.hasFocus():
                curr.setText(1, text) # 셀렉터는 1번 컬럼

    def update_type_data(self, text):
        """Type Into 전용: 셀렉터와 텍스트를 각각 다른 컬럼에 저장"""
        curr = self.tree.currentItem()
        if not curr or "Type Into" not in curr.text(0): return
        
        # 현재 포커스가 되어 있는 입력창이 무엇인지 확인하여 저장 위치 결정
        if self.type_selector_input.hasFocus():
            curr.setText(1, text) # 1번 컬럼에 Selector 저장
        elif self.type_text_input.hasFocus():
            curr.setText(2, text) # 2번 컬럼에 실제 입력할 Text 저장
            
    # Tree 추가
    def add_to_tree(self, name):
        selected = self.tree.currentItem()
        # 트리 아이템 생성: [기능 이름, 설정값(Selector 등), 결과값 저장]
        new_item = QTreeWidgetItem([name, "", ""])
        
        print("add_to_tree 호출: ", name)
        # 제어문(For, If)은 아이템 하위에 추가될 수 있도록 설정
        if "Loop" in name or "If" in name:
            new_item.setBackground(0, Qt.GlobalColor.lightGray)
        
        if selected:
            selected.addChild(new_item)
            selected.setExpanded(True)
        else:
            self.tree.addTopLevelItem(new_item)

    # Tree 삭제
    def delete_item(self):
        root = self.tree.invisibleRootItem()
        for item in self.tree.selectedItems():
            (item.parent() or root).removeChild(item)
    
    # RPA 실행
    def run_workflow(self):
        print("RPA 수행 시작")
        self.status_bar.showMessage("🚀 실행 중...")
        self.btn_run.setEnabled(False)

        def walk_tree(item):
            action = item.text(0)
            value = item.text(1)

            # ActivityRunner에게 실행을 완전히 위임합니다. (if-elif 삭제!)
            ActivityRunner.run(action, value, self.browser)

            # 자식들도 똑같이 실행 (부모의 브라우저 상태는 self.browser가 유지)
            for i in range(item.childCount()):
                walk_tree(item.child(i))

        try:
            root = self.tree.invisibleRootItem()
            for i in range(root.childCount()):
                walk_tree(root.child(i))
        finally:
            print("RPA 수행 종료")
            self.btn_run.setEnabled(True)
            self.status_bar.showMessage("✅ 완료")

    # UI 요소 추출
    def capture_element_logic(self):
        """버튼 클릭 시 실행되는 추출 로직"""
        # 1. 누가 이 함수를 불렀는지 확인 (Click 버튼인지 Type 버튼인지)
        sender_button = self.sender() 
        curr_item = self.tree.currentItem()
        if not curr_item: return

        # 2. 브라우저 체크 로직 (기존과 동일)
        if not self.browser.driver:
            parent = curr_item.parent()
            target_node = curr_item if "Open Browser" in curr_item.text(0) else parent
            
            if target_node and "Open Browser" in target_node.text(0):
                url = target_node.text(1) if target_node.text(1) else "https://google.com"
                self.browser.open_browser(url)
            else:
                self.status_bar.showMessage("❌ 오류: 상위에 'Open Browser'가 필요합니다.")
                return

        # 3. 버튼 상태 변경 (self.btn_capture 대신 sender_button 사용)
        if sender_button:
            sender_button.setEnabled(False)
            sender_button.setText("🖱️ 클릭 대기 중...")
        
        self.browser.inject_recorder_script()

        captured_selector = None
        # 루프 내부 (생략 - 기존 코드 유지)
        for _ in range(60):
            captured_selector = self.browser.check_captured_value()
            if captured_selector: break
            QApplication.processEvents()
            time.sleep(0.5)
        
        # 4. 결과 반영 및 버튼 복구
        if captured_selector:
            # 현재 선택된 아이템의 종류에 따라 적절한 입력창에 값 넣어주기
            if "Click" in curr_item.text(0):
                self.click_selector_input.setText(captured_selector)
            elif "Type" in curr_item.text(0):
                self.type_selector_input.setText(captured_selector)
            
            self.status_bar.showMessage(f"✅ 추출 성공: {captured_selector}")
        
        if sender_button:
            sender_button.setEnabled(True)
            sender_button.setText("🔍 요소 추출 시작")
            
    print("--- 모든 작업 완료 ---")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RPAMainWindow()
    window.show()
    sys.exit(app.exec())