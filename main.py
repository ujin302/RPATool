import sys
import time
from PyQt6.QtWidgets import *
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from engine.core import *
from engine.browser import BrowserEngine

class RPAStudio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.browser = BrowserEngine()
        self.variables = {} # {name: value}
        self.setWindowTitle("Gemini RPA Studio - UiPath Concept")
        self.setGeometry(100, 100, 1400, 900)
        self.init_ui()

    def init_ui(self):
        # 메인 레이아웃 (좌: 액티비티 / 중: 워크플로우 / 우: 속성&변수)
        main_layout = QHBoxLayout()
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 1. Activities Panel (Left)
        self.act_list = QListWidget()
        self.setup_activities_menu()
        
        act_group = QGroupBox("Activities")
        act_vbox = QVBoxLayout(act_group)
        act_vbox.addWidget(self.act_list)
        splitter.addWidget(act_group)

        # 2. WorkFlow Panel (Center)
        workflow_container = QWidget()
        wf_layout = QVBoxLayout(workflow_container)
        
        btn_layout = QHBoxLayout()
        self.btn_run = QPushButton("▶ Run All")
        self.btn_run.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold;")
        self.btn_run.clicked.connect(self.run_all)
        self.btn_del = QPushButton("🗑 Delete Item")
        self.btn_del.clicked.connect(self.delete_item)
        btn_layout.addWidget(self.btn_run)
        btn_layout.addWidget(self.btn_del)
        
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Workflow Items"])
        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.tree.itemClicked.connect(self.show_properties)
        
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(150)
        self.log_output.setPlaceholderText("Execution logs will appear here...")

        wf_layout.addLayout(btn_layout)
        wf_layout.addWidget(self.tree, 7)
        wf_layout.addWidget(QLabel("<b>Log</b>"))
        wf_layout.addWidget(self.log_output, 3)
        splitter.addWidget(workflow_container)

        # 3. Properties & Variables Panel (Right)
        right_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Properties
        self.prop_scroll = QScrollArea()
        self.prop_scroll.setWidgetResizable(True)
        self.prop_widget = QWidget()
        self.prop_layout = QVBoxLayout(self.prop_widget)
        self.prop_scroll.setWidget(self.prop_widget)
        
        prop_group = QGroupBox("Properties")
        prop_vbox = QVBoxLayout(prop_group)
        prop_vbox.addWidget(self.prop_scroll)
        
        # Variables
        var_group = QGroupBox("Variables")
        var_vbox = QVBoxLayout(var_group)
        self.var_table = QTableWidget(0, 3)
        self.var_table.setHorizontalHeaderLabels(["Name", "Type", "Value"])
        self.var_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        btn_add_var = QPushButton("+ Create Variable")
        btn_add_var.clicked.connect(self.add_variable_row)
        var_vbox.addWidget(btn_add_var)
        var_vbox.addWidget(self.var_table)

        right_splitter.addWidget(prop_group)
        right_splitter.addWidget(var_group)
        splitter.addWidget(right_splitter)

        splitter.setSizes([200, 600, 400])
        self.setCentralWidget(splitter)

    # --- UI 로직 함수들 ---

    def setup_activities_menu(self):
        acts = [
            ("🌐 Open Browser", "Parent"),
            ("🖱 Click", "Leaf"),
            ("⌨ Type Into", "Leaf"),
            ("🔍 Check Element", "Leaf"),
            ("❌ Close Browser", "Leaf"),
            ("❓ IF", "Parent")
        ]
        for name, type_info in acts:
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, type_info)
            self.act_list.addItem(item)
        self.act_list.itemDoubleClicked.connect(self.add_to_workflow)

    def add_to_workflow(self, item):
        name = item.text()
        type_info = item.data(Qt.ItemDataRole.UserRole)
        
        # 1. 새 액티비티 객체 생성
        if "Open Browser" in name: act_obj = OpenBrowserAct(name)
        elif "Click" in name: act_obj = ClickAct(name)
        elif "Type Into" in name: act_obj = TypeIntoAct(name)
        elif "IF" in name: act_obj = IfAct(name)
        else: act_obj = ClickAct(name)

        tree_item = QTreeWidgetItem([name])
        tree_item.setData(0, Qt.ItemDataRole.UserRole, act_obj)
        
        # 2. 부모 노드 제약 체크
        current = self.tree.currentItem()
        
        # 선택된 아이템이 있고, 그 아이템이 ParentActivity(부모 노드)인 경우에만 자식으로 추가
        if current:
            current_act_obj = current.data(0, Qt.ItemDataRole.UserRole)
            if isinstance(current_act_obj, ParentActivity):
                current.addChild(tree_item)
                current.setExpanded(True)
            else:
                # 부모가 될 수 없는 노드(Leaf)가 선택되어 있다면, 그 상위(Root 등)에 추가
                self.tree.addTopLevelItem(tree_item)
        else:
            # 선택된 게 없으면 최상위에 추가
            self.tree.addTopLevelItem(tree_item)

    def show_properties(self, item):
        while self.prop_layout.count():
            item_to_remove = self.prop_layout.takeAt(0)
            if item_to_remove.widget():
                item_to_remove.widget().deleteLater()
                
        act_obj = item.data(0, Qt.ItemDataRole.UserRole)
        if not act_obj: return

        props_to_show = []
        if isinstance(act_obj, OpenBrowserAct): props_to_show = ["URL"]
        elif isinstance(act_obj, ClickAct): props_to_show = ["Selector"]
        elif isinstance(act_obj, TypeIntoAct): props_to_show = ["Selector", "Text"]
        elif isinstance(act_obj, IfAct): props_to_show = ["Condition"]

        for prop_name in props_to_show:
            label = QLabel(f"<b>{prop_name}</b>")
            self.prop_layout.addWidget(label)
            
            # --- Selector 속성일 경우 'UI 추출' 버튼 추가 ---
            if prop_name == "Selector":
                h_layout = QHBoxLayout()
                edit = QLineEdit(str(act_obj.props.get(prop_name, "")))
                edit.setPlaceholderText("요소를 추출하세요")
                edit.textChanged.connect(lambda t, p=prop_name: self.update_prop(act_obj, p, t))
                
                btn_capture = QPushButton("🔍 UI 추출")
                btn_capture.setStyleSheet("background-color: #e67e22; color: white; font-weight: bold;")
                # 버튼 클릭 시 추출 로직 연결 (아래 정의할 함수)
                btn_capture.clicked.connect(lambda ch, e=edit: self.capture_ui_element(e))
                
                h_layout.addWidget(edit)
                h_layout.addWidget(btn_capture)
                self.prop_layout.addLayout(h_layout)
            else:
                # 일반 입력창
                edit = QLineEdit(str(act_obj.props.get(prop_name, "")))
                edit.textChanged.connect(lambda t, p=prop_name: self.update_prop(act_obj, p, t))
                self.prop_layout.addWidget(edit)
        
        self.prop_layout.addStretch()

    def capture_ui_element(self, target_edit):
        """브라우저에서 UI 요소를 가로채서 에디트에 입력"""
        self.log("UI 추출 모드 시작... 브라우저에서 요소를 클릭하세요.")
        
        # 1. 스크립트 주입
        self.browser.inject_recorder_script()
        
        # 2. 루프를 돌며 캡처된 값이 있는지 확인 (비동기 처리 대신 단순 루프)
        captured = None
        for _ in range(100): # 약 50초 대기
            captured = self.browser.check_captured_value()
            if captured:
                break
            QApplication.processEvents() # UI가 멈추지 않게 처리
            time.sleep(0.5)

        if captured:
            target_edit.setText(captured)
            self.log(f"UI 추출 성공: {captured}")
        else:
            self.log("UI 추출 시간 초과 또는 취소됨.")
        
        # 3. 레코더 중지 (테두리 제거 등)
        self.browser.stop_recorder()

    def update_prop(self, obj, key, val):
        obj.props[key] = val

    def add_variable_row(self):
        row = self.var_table.rowCount()
        self.var_table.insertRow(row)
        self.var_table.setItem(row, 0, QTableWidgetItem(f"var_{row}"))
        combo = QComboBox()
        combo.addItems(["String", "Int", "Boolean", "List"])
        self.var_table.setCellWidget(row, 1, combo)
        self.var_table.setItem(row, 2, QTableWidgetItem(""))

    def log(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.log_output.append(f"[{ts}] {msg}")

    def parse_text(self, text):
        """{변수명}을 찾아 실제 값으로 치환"""
        self.sync_variables()
        parsed = text
        for name, val in self.variables.items():
            if f"{{{name}}}" in text:
                parsed = parsed.replace(f"{{{name}}}", str(val))
        return parsed

    def sync_variables(self):
        self.variables = {}
        for r in range(self.var_table.rowCount()):
            name = self.var_table.item(r, 0).text()
            val = self.var_table.item(r, 2).text()
            self.variables[name] = val

    def run_all(self):
        self.log_output.clear()
        self.log("시작")
        print("실행 시작...")
        
        # 1. 실행 직전에 테이블의 데이터를 self.variables에 동기화 (가장 중요!)
        self.sync_variables()
        print(f"현재 로드된 변수: {self.variables}")
        
        root = self.tree.invisibleRootItem()
        for i in range(root.childCount()):
            item = root.child(i)
            # 재귀적으로 트리 구조 반영
            self.execute_recursive(item)
                
        self.log("종료")
        print("실행 종료")

    def resolve_variables(self, text):
        """텍스트 내의 {변수명}을 실제 값으로 변환 (대소문자 무시 보완)"""
        if not isinstance(text, str) or '{' not in text:
            return text
        
        import re
        pattern = r"\{(.*?)\}"
        
        def replace_match(match):
            # 사용자가 입력한 중괄호 안의 이름
            var_name = match.group(1).strip()
            
            # 1. 변수 목록에서 정확히 일치하는지 확인
            if var_name in self.variables:
                return str(self.variables[var_name])
            
            # 2. 대소문자 실수 방지 (모두 소문자로 변환해서 비교)
            for k, v in self.variables.items():
                if k.lower() == var_name.lower():
                    return str(v)
            
            # 3. 못 찾으면 원래 문자열 {var_name} 그대로 유지
            return match.group(0)
        
        return re.sub(pattern, replace_match, text)

    def resolve_variables(self, text):
        """텍스트 내의 {변수명}을 실제 값으로 변환"""
        if not isinstance(text, str):
            return text
        
        import re
        # {변수명} 패턴을 찾아서 self.variables 딕셔너리에서 가져옴
        pattern = r"\{(.*?)\}"
        
        def replace_match(match):
            var_name = match.group(1)
            # 변수 목록에 있으면 치환, 없으면 원래 문자열 그대로 유지
            return str(self.variables.get(var_name, match.group(0)))
        
        return re.sub(pattern, replace_match, text)

    def execute_recursive(self, item):
        act_obj = item.data(0, Qt.ItemDataRole.UserRole)
        if not act_obj: return

        self.log(f"{act_obj.name} 작업 실행")

        try:
            # --- 변수 치환 처리 구간 ---
            # 속성값들 중 변수 처리가 필요한 항목들(URL, Selector, Text 등)을 치환
            resolved_props = {}
            for key, value in act_obj.props.items():
                resolved_props[key] = self.resolve_variables(value)
            # ------------------------

            if isinstance(act_obj, OpenBrowserAct):
                self.browser.open_browser(resolved_props.get("URL", ""))

            elif isinstance(act_obj, ClickAct):
                self.browser.click_element(resolved_props.get("Selector", ""))

            elif isinstance(act_obj, TypeIntoAct):
                # 변수가 치환된 text가 들어갑니다.
                self.browser.type_into(resolved_props.get("Selector", ""), resolved_props.get("Text", ""))

            # 자식 노드 실행
            for i in range(item.childCount()):
                self.execute_recursive(item.child(i))

        except Exception as e:
            self.log(f"❌ {act_obj.name} 실행 중 오류: {str(e)}")

    def delete_item(self):
        curr = self.tree.currentItem()
        if curr:
            parent = curr.parent() or self.tree.invisibleRootItem()
            parent.removeChild(curr)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 스타일 지정 (UiPath 느낌의 깔끔한 테마)
    app.setStyle("Fusion")
    studio = RPAStudio()
    studio.show()
    sys.exit(app.exec())