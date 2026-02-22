import re
from abc import ABC, abstractmethod

class Activity(ABC):
    def __init__(self, name, icon=""):
        self.name = name
        self.icon = icon
        self.props = {} # {'URL': '', 'Selector': '', ...}
        self.output_var = "" # 결과 저장 변수명

    @abstractmethod
    def run(self, engine):
        pass

class ParentActivity(Activity):
    """자식을 가질 수 있는 액티비티 (Open Browser, IF)"""
    def __init__(self, name, icon=""):
        super().__init__(name, icon)
        self.children = []

class LeafActivity(Activity):
    """자식을 가질 수 없는 액티비티 (Click, Type Into 등)"""
    pass

# --- 구현체 액티비티들 ---

class OpenBrowserAct(ParentActivity):
    def run(self, engine):
        url = engine.parse_text(self.props.get('URL', ''))
        engine.log(f"{self.name} 실행: {url}")
        success = engine.browser.open_browser(url)
        if success:
            for child in self.children:
                child.run(engine)

class ClickAct(LeafActivity):
    def run(self, engine):
        selector = engine.parse_text(self.props.get('Selector', ''))
        engine.log(f"{self.name} 실행: {selector}")
        engine.browser.click_element(selector)

class TypeIntoAct(LeafActivity):
    def run(self, engine):
        selector = engine.parse_text(self.props.get('Selector', ''))
        text = engine.parse_text(self.props.get('Text', ''))
        engine.log(f"{self.name} 실행: '{text}' -> {selector}")
        engine.browser.type_into(selector, text)

class IfAct(ParentActivity):
    def __init__(self, name, icon=""):
        super().__init__(name, icon)
        self.then_branch = []
        self.else_branch = []

    def run(self, engine):
        cond = engine.parse_text(self.props.get('Condition', 'False'))
        # 간단한 eval 혹은 문자열 비교 로직
        is_true = str(cond).lower() == 'true'
        engine.log(f"IF 조건 확인: {is_true}")
        
        target = self.then_branch if is_true else self.else_branch
        for act in target:
            act.run(engine)