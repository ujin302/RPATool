import sys
import time
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QTreeWidget, QTreeWidgetItem,
                             QLabel, QLineEdit, QSplitter, QAbstractItemView, QStackedWidget,
                             QTableWidget, QTableWidgetItem, QHeaderView, QComboBox, QMenu)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from engine.browser import BrowserEngine

# --- 1. 변수 ---
class Variable:
    def __init__(self, var_type="String", value=""):
        self.var_type = var_type  # 예: String, Boolean, Integer
        self.value = value        # 실제 저장된 값

    def __repr__(self):
        return f"[{self.var_type}] {self.value}"

# --- 1. 속성창 공용 모듈 (유형별 클래스화) ---

class PropertyInput(QWidget):
    def __init__(self, label_text, placeholder="", main_win=None):
        super().__init__()
        self.main_win = main_win
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5)
        
        # 라벨 영역
        label_layout = QHBoxLayout()
        label_layout.addWidget(QLabel(f"<b>{label_text}</b>"))
        
        # 💡 변수 선택 버튼 추가 (f(x) 아이콘)
        self.btn_var = QPushButton("f(x)")
        self.btn_var.setFixedSize(30, 20)
        self.btn_var.setToolTip("변수 목록 보기")
        self.btn_var.clicked.connect(self.show_variable_menu)
        label_layout.addWidget(self.btn_var)
        
        layout.addLayout(label_layout)
        
        self.input = QLineEdit()
        self.input.setPlaceholderText(placeholder)
        layout.addWidget(self.input)

    def show_variable_menu(self):
        """저장된 변수 목록을 팝업 메뉴로 표시"""
        if not self.main_win or not self.main_win.variables:
            return

        menu = QMenu(self)
        for var_name in self.main_win.variables.keys():
            # 메뉴 아이템 추가
            action = menu.addAction(f"{{{var_name}}}")
            # 클릭 시 입력창 커서 위치에 {변수명} 삽입
            action.triggered.connect(lambda ch, n=var_name: self.input.insert(f"{{{n}}}"))
        
        # 버튼 아래에 메뉴 띄우기
        menu.exec(self.btn_var.mapToGlobal(self.btn_var.rect().bottomLeft()))

class SelectorModule(QWidget):
    """셀렉터 추출 버튼이 포함된 모듈"""
    def __init__(self, label_text, capture_func):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 5)
        layout.addWidget(QLabel(f"<b>{label_text}</b>"))
        self.input = QLineEdit()
        self.input.setPlaceholderText("요소를 추출하세요")
        self.input.setReadOnly(True) # 직접 타이핑 방지
        layout.addWidget(self.input)
        
        self.btn = QPushButton("🔍 요소 추출 시작")
        self.btn.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold; padding: 5px;")
        self.btn.clicked.connect(capture_func)
        layout.addWidget(self.btn)

# --- 2. 액티비티별 속성 그룹 정의 ---

class OpenBrowserProps(QWidget):
    def __init__(self, callback):
        super().__init__()
        layout = QVBoxLayout(self)
        self.url = PropertyInput("URL 주소", "https://www.naver.com")
        self.url.input.textChanged.connect(lambda t: callback(1, t))
        layout.addWidget(self.url)

class ClickElementProps(QWidget):
    def __init__(self, capture_func, callback):
        super().__init__()
        layout = QVBoxLayout(self)
        self.selector = SelectorModule("Target Selector", capture_func)
        self.selector.input.textChanged.connect(lambda t: callback(1, t))
        layout.addWidget(self.selector)

class TypeIntoProps(QWidget):
    def __init__(self, capture_func, callback):
        super().__init__()
        layout = QVBoxLayout(self)
        self.selector = SelectorModule("Target Selector", capture_func)
        self.text = PropertyInput("Input Text")
        self.selector.input.textChanged.connect(lambda t: callback(1, t))
        self.text.input.textChanged.connect(lambda t: callback(2, t))
        layout.addWidget(self.selector)
        layout.addWidget(self.text)

class CheckElementProps(QWidget):
    def __init__(self, capture_func, callback):
        super().__init__()
        layout = QVBoxLayout(self)
        self.selector = SelectorModule("Check Target Selector", capture_func)
        self.var_name = PropertyInput("Output Variable (Boolean)", "결과 저장 변수명")
        self.selector.input.textChanged.connect(lambda t: callback(1, t))
        self.var_name.input.textChanged.connect(lambda t: callback(3, t))
        layout.addWidget(self.selector)
        layout.addWidget(self.var_name)

# --- 3. 액티비티 실행 관리자 ---

class ActivityRunner:
    @staticmethod
    def run(item, engine, main_win):
        # --- [1단계] 원본 데이터 추출 ---
        action_name = item.text(0)
        raw_col1 = item.text(1)  # Selector 또는 URL 원본
        raw_col2 = item.text(2)  # 입력값 원본
        col3 = item.text(3)      # 출력 변수명 (치환 대상 아님)

        # --- [2단계] 변수 치환(Parsing) 헬퍼 함수 ---
        def parse_value(text):
            if not text: return ""
            # 텍스트 안에 { 가 없으면 변수가 없는 것이므로 즉시 반환 (최적화)
            if "{" not in text:
                return text
                
            parsed_text = text
            for name, var_obj in main_win.variables.items():
                placeholder = "{" + name + "}"
                if placeholder in parsed_text:
                    # Variable 객체의 value를 가져와서 문자열로 교체
                    # 주의: var_obj는 앞서 만든 Variable 클래스의 인스턴스임
                    parsed_text = parsed_text.replace(placeholder, str(var_obj.value))
            return parsed_text

        # 🚀 원본을 바탕으로 변수가 치환된 최종값 생성
        val1 = parse_value(raw_col1)
        val2 = parse_value(raw_col2)

        # --- [3단계] 실행 레지스트리 (치환된 val1, val2 사용) ---
        registry = {
            "🌐 Open Browser": lambda: engine.open_browser(val1),
            "🖱️ Click Element": lambda: engine.click_element(val1),
            "⌨️ Type Into": lambda: engine.type_into(val1, val2),
            "🔍 Check Element": lambda: engine.check_element(val1),
            "🌐 Close Browser": lambda: engine.close_browser()
        }

        # --- [4단계] 실행 및 결과 저장 (이전과 동일) ---
        for key, func in registry.items():
            if key in action_name:
                print(f"▶ 실행 시작: {action_name}")
                result = func() # 실제 엔진 함수 호출
                
                # 결과값 저장 로직 (Variable 객체 업데이트)
                if result is not None and col3.strip():
                    var_name = col3.strip()
                    if var_name in main_win.variables:
                        main_win.variables[var_name].value = result
                    else:
                        v_type = "Boolean" if isinstance(result, bool) else "String"
                        main_win.variables[var_name] = Variable(v_type, result)
                    
                    main_win.update_var_table_from_dict()
                    QApplication.processEvents()
                
                return result

# --- 4. 메인 윈도우 ---

class RPAMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.browser = BrowserEngine()
        # self.variables = { "변수명": Variable객체 }
        self.variables = {}
        self.setWindowTitle("Gemini RPA Studio")
        self.setGeometry(100, 100, 1200, 800)
        self.init_ui()
        self.tree.itemSelectionChanged.connect(self.on_item_selected)

    def init_ui(self):
        main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # 왼쪽: 액티비티 바
        activity_widget = QWidget()
        act_layout = QVBoxLayout(activity_widget)
        actions = [
            ("🌐 Open Browser", "#3498db"), ("🖱️ Click Element", "#e67e22"),
            ("⌨️ Type Into", "#2ecc71"), ("🔍 Check Element", "#9b59b6"),
            ("🌐 Close Browser", "#34495e")
        ]
        for name, color in actions:
            btn = QPushButton(name)
            btn.setStyleSheet(f"background-color: {color}; color: white; padding: 10px; text-align: left;")
            btn.clicked.connect(lambda ch, n=name: self.add_to_tree(n))
            act_layout.addWidget(btn)
        act_layout.addStretch()
        main_splitter.addWidget(activity_widget)

        # 중앙: 워크플로우 트리
        workflow_widget = QWidget()
        flow_layout = QVBoxLayout(workflow_widget)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Sequence", "Hidden1", "Hidden2", "Hidden3"])
        for i in range(1, 4): self.tree.setColumnHidden(i, True) # 데이터 컬럼 숨김
        # 항목을 마우스로 잡고 옮길 수 있게 설정
        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        flow_layout.addWidget(self.tree)
        
        # 실행 관련
        btns = QHBoxLayout()
        run_all = QPushButton("▶ Run All"); run_all.clicked.connect(self.run_workflow)
        btn_delete = QPushButton("🗑️ Delete Selected"); btn_delete.clicked.connect(self.delete_item)
        btns.addWidget(run_all)
        btns.addWidget(btn_delete)
        flow_layout.addLayout(btns)
        main_splitter.addWidget(workflow_widget)

        # 오른쪽: 속성창 (StackedWidget 활용)
        self.prop_container = QStackedWidget()
        self.prop_map = {
            "🌐 Open Browser": OpenBrowserProps(self.update_tree_data),
            "🖱️ Click Element": ClickElementProps(self.capture_element_logic, self.update_tree_data),
            "⌨️ Type Into": TypeIntoProps(self.capture_element_logic, self.update_tree_data),
            "🔍 Check Element": CheckElementProps(self.capture_element_logic, self.update_tree_data)
        }
        for widget in self.prop_map.values(): self.prop_container.addWidget(widget)
        
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.addWidget(QLabel("<b>🛠️ Properties</b>"))
        right_layout.addWidget(self.prop_container)
        right_layout.addStretch()
        
        # --- 변수 모니터 패널 추가 ---
        right_layout.addSpacing(20) # 간격
        self.var_monitor = self.init_variable_panel()
        right_layout.addWidget(self.var_monitor)
        
        main_splitter.addWidget(right_panel)

        main_splitter.setSizes([150, 600, 350])
        self.setCentralWidget(main_splitter)

    def init_variable_panel(self):
        var_panel = QWidget()
        layout = QVBoxLayout(var_panel)
        
        # 상단 레이아웃
        header = QHBoxLayout()
        header.addWidget(QLabel("<b>📊 Variables</b>"))
        self.btn_add_var = QPushButton("+ 변수 생성")
        self.btn_add_var.clicked.connect(self.add_new_variable)
        header.addWidget(self.btn_add_var)
        layout.addLayout(header)

        # 테이블 설정 (이름, 타입, 값)
        self.var_table = QTableWidget(0, 3)
        self.var_table.setHorizontalHeaderLabels(["Name", "Type", "Value"])
        self.var_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.var_table.itemChanged.connect(self.on_var_table_changed)
        
        layout.addWidget(self.var_table)
        return var_panel
    
    def add_new_variable(self):
        """새로운 변수 객체 생성 및 테이블 행 추가"""
        row = self.var_table.rowCount()
        self.var_table.blockSignals(True) # 설정 중 시그널 발생 방지
        
        self.var_table.insertRow(row)
        
        # 1. 변수명 아이템
        var_name = f"var_{row}"
        name_item = QTableWidgetItem(var_name)
        self.var_table.setItem(row, 0, name_item)

        # 2. 타입 선택 콤보박스
        type_combo = QComboBox()
        type_combo.addItems(["String", "Boolean", "Integer"])
        type_combo.currentTextChanged.connect(lambda: self.sync_variables_from_table())
        self.var_table.setCellWidget(row, 1, type_combo)

        # 3. 값 아이템
        value_item = QTableWidgetItem("")
        self.var_table.setItem(row, 2, value_item)

        # 4. 실제 데이터 객체 생성 및 저장
        self.variables[var_name] = Variable("String", "")
        
        self.var_table.blockSignals(False)
        print(f"✨ 변수 생성: {var_name}")

    def load_data_to_props(self, item, widget):
        # 아이템을 선택했을 때 트리의 숨겨진 텍스트를 입력창에 복원
        if isinstance(widget, OpenBrowserProps):
            widget.url.input.setText(item.text(1)) # 예: {target_url} 이 그대로 들어감
        elif isinstance(widget, TypeIntoProps):
            widget.selector.input.setText(item.text(1))
            widget.text.input.setText(item.text(2)) # 예: 안녕하세요 {user_name}님
            
    def sync_variables_from_table(self):
        """테이블의 모든 정보를 읽어 self.variables 딕셔너리 동기화"""
        new_vars = {}
        for row in range(self.var_table.rowCount()):
            name_item = self.var_table.item(row, 0)
            value_item = self.var_table.item(row, 2)
            type_widget = self.var_table.cellWidget(row, 1) # 콤보박스

            if name_item and type_widget:
                name = name_item.text().strip()
                v_type = type_widget.currentText()
                v_value = value_item.text() if value_item else ""
                
                if name:
                    new_vars[name] = Variable(v_type, v_value)
        
        self.variables = new_vars
        print(f"🔄 변수 동기화 완료: {self.variables}")

    def on_var_table_changed(self, item):
        """텍스트 수정 시 동기화 호출"""
        self.sync_variables_from_table()
    
    def refresh_variable_table(self):
        """self.variables 딕셔너리의 내용을 테이블에 업데이트"""
        self.var_table.setRowCount(len(self.variables))
        for i, (name, value) in enumerate(self.variables.items()):
            self.var_table.setItem(i, 0, QTableWidgetItem(str(name)))
            self.var_table.setItem(i, 1, QTableWidgetItem(str(value)))

    def on_item_selected(self):
        item = self.tree.currentItem()
        if not item: return
        name = item.text(0)
        
        for key, widget in self.prop_map.items():
            if key in name:
                self.prop_container.setCurrentWidget(widget)
                self.load_data_to_props(item, widget)
                break

    def load_data_to_props(self, item, widget):
        """트리의 숨겨진 값을 속성창 UI에 복원"""
        # 액티비티 타입별로 입력창을 찾아 값 채우기
        if isinstance(widget, OpenBrowserProps):
            widget.url.input.setText(item.text(1))
        elif isinstance(widget, ClickElementProps):
            widget.selector.input.setText(item.text(1))
        elif isinstance(widget, TypeIntoProps):
            widget.selector.input.setText(item.text(1))
            widget.text.input.setText(item.text(2))
        elif isinstance(widget, CheckElementProps):
            widget.selector.input.setText(item.text(1))
            widget.var_name.input.setText(item.text(3))

    def update_tree_data(self, col, text):
        """속성창에서 입력한 값을 현재 아이템의 숨겨진 컬럼에 저장"""
        item = self.tree.currentItem()
        if item: item.setText(col, text)

    def add_to_tree(self, name):
        item = QTreeWidgetItem([name, "", "", ""])
        self.tree.addTopLevelItem(item)
        self.tree.setCurrentItem(item)

    def delete_item(self):
        root = self.tree.invisibleRootItem()
        for item in self.tree.selectedItems():
            (item.parent() or root).removeChild(item)
            
    def run_workflow(self):
        root = self.tree.invisibleRootItem()
        for i in range(root.childCount()):
            ActivityRunner.run(root.child(i), self.browser, self)

    def capture_element_logic(self):
        """요소 추출 및 현재 활성화된 속성창 위젯에 값 전달"""
        curr_item = self.tree.currentItem()
        if not curr_item: return
        
        self.browser.inject_recorder_script()
        captured = None
        for _ in range(60):
            captured = self.browser.check_captured_value()
            if captured: break
            QApplication.processEvents()
            time.sleep(0.5)

        if captured:
            active_widget = self.prop_container.currentWidget()
            # 현재 떠있는 속성창의 'selector' 입력을 찾아 텍스트 설정
            if hasattr(active_widget, 'selector'):
                active_widget.selector.input.setText(captured)
        
        self.browser.stop_recorder()
        
class LogMessageProps(QWidget):
    def __init__(self, callback):
        super().__init__()
        layout = QVBoxLayout(self)
        # 메시지 입력창 (Col 2에 저장하도록 설정)
        self.message = PropertyInput("로그 메시지", "출력할 내용을 입력하세요 (변수 확인은 {변수명})")
        self.message.input.textChanged.connect(lambda t: callback(2, t))
        layout.addWidget(self.message)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = RPAMainWindow()
    window.show()
    sys.exit(app.exec())