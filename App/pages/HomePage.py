from .Page import Page, Pages
from App.dialogs import CreationDialog
from PySide6.QtWidgets import QLabel, QVBoxLayout, QPushButton, QScrollArea, QWidget, QHBoxLayout, QLayout
from PySide6.QtCore import QSize, Qt, QPoint, QTimer
from PySide6.QtGui import QIcon
from App.services import DataManager, Board
from App.widgets import ClickableWidget
from collections.abc import Callable
from App import utils
from qframelesswindow import FramelessMainWindow

class HomePage(Page):

    def __init__(self, datamanager: DataManager, navigateHandle: Callable[[str], None], dataTransfer: Callable[[str, dict], None]):
        super().__init__(datamanager, navigateHandle, dataTransfer)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 30, 0, 0)
        self.createBtn = QPushButton(parent=self)
        self.createBtn.clicked.connect(self._createDialog)
        self.createBtn.setIcon(QIcon(utils.resource_path("ui/createboard.png")))
        self.createBtn.setIconSize(QSize(80, 80))
        self.createBtn.adjustSize()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; }")

        self.boardsContainer = QWidget(self)
        self.boardsContainer.setObjectName("boardsContainer")
        self.boardsListLay = QVBoxLayout(self.boardsContainer)
        self.boardsListLay.setSpacing(10)
        self.boardsListLay.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.boardsListLay.addStretch()
        self.boardsListLay.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.boardsContainer.setStyleSheet("""
                                           QWidget#boardsContainer {
                                            background-color: #516469; 
                                            border: 2px solid white; 
                                            border-radius: 5px;
                                           }""")

        scroll.setWidget(self.boardsContainer)
        layout.addStretch()
        layout.addWidget(scroll, stretch=1)
        # btn.clicked.connect(lambda: switch_page_callback("board") if switch_page_callback else None)

        # layout.addWidget(createBtn)
        self.createBtn.show()

        self.updateBoardsList()
        QTimer.singleShot(0, self.windowSizeUpdate) # без небольшой задержки по вызову бывает баг с смещением по ширине у кнопки
    
    
    def windowSizeUpdate(self):
        rightBottomCorner = self.boardsContainer.mapTo(self, self.boardsContainer.rect().bottomRight()) - QPoint(self.createBtn.width(), self.createBtn.height())
        self.createBtn.move(rightBottomCorner)
        self.createBtn.raise_()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.windowSizeUpdate()
    
    # def _clearBoardsList(self):
    #     while self.boardsListLay.count():
    #         item = self.boardsListLay.takeAt(0)
    #         widget = item.widget()
    #         if widget:
    #             widget.setParent(None)
    #             widget.deleteLater()

    def onBoardDelete(self, boardWidget: ClickableWidget, bid: str):
        boardWidget.hide()
        boardWidget.deleteLater()
        self.datamanager.data.boards.pop(bid, None)

        utils.logger.info(f"Удалена доска {bid}")

        self.datamanager.save()

    def updateBoardsList(self):
        boards: dict[str, Board] = self.datamanager.data.boards

        utils.clearLayoutWidgets(self.boardsListLay)

        for key, board in boards.items():
            boardWidget = ClickableWidget()
            boardWidget.setObjectName("boardsListItem")
            boardWidget.setFixedHeight(120)
            boardWidget.setStyleSheet("""
                QWidget#boardsListItem {
                    border: 2px solid #3E8A9C;
                    border-radius: 12px;
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                               stop:0 #2A3B42, stop:1 #1A2B32);
                    padding: 10px;
                }
                QWidget#boardsListItem:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                               stop:0 #3C5360, stop:1 #2A4250);
                    border-color: #8ACBDB;
                }
            """)
            
            boardLay = QVBoxLayout(boardWidget)
            boardLay.setSpacing(6)
            boardLay.setContentsMargins(12, 8, 12, 8)

            titleLay = QVBoxLayout()
            title = QLabel("Title: " + board.title)
            boardId = QLabel("ID: " + key)
            boardId.setAlignment(Qt.AlignmentFlag.AlignTop)
            boardId.setStyleSheet("font-size: 10px; color: gray;")
            titleLay.addWidget(title)
            titleLay.addWidget(boardId)
            titleLay.setSpacing(3)
            desc = QLabel("Desc: " + board.description)
            desc.setAlignment(Qt.AlignmentFlag.AlignTop)
            titleLay.setAlignment(Qt.AlignmentFlag.AlignTop)

            deleteBtn = QPushButton()
            deleteBtn.setIcon(QIcon(utils.resource_path("ui/close.png")))
            deleteBtn.setIconSize(QSize(20, 20))
            deleteBtn.clicked.connect(lambda: self.onBoardDelete(boardWidget, key))

            boardLay.addLayout(titleLay)
            boardLay.addWidget(desc)

            actionLay = QHBoxLayout()
            actionLay.setSpacing(8)
            actionLay.addStretch(1)
            actionLay.addWidget(deleteBtn)
            boardLay.addLayout(actionLay)

            boardWidget.clicked.connect(lambda k=key: self.selectBoard(k)) # оказывается ламбда не запоминает значения, а лишь присваивает ссылки, вот те раз
            # благо славненький чат джпт подсказал что от этого можно избавится если присвоить параметр другому параметру

            self.boardsListLay.addWidget(boardWidget)

            for w in (title, boardId, desc):
                w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    

    def selectBoard(self, key: str) -> None: 
        utils.logger.info(f"Выбор доски {key}")
        self.dataTransfer(Pages.BOARD, {"bid": key})
        self.navigateHandle(Pages.BOARD)


    def _createDialog(self):
        boardCreation = CreationDialog(self.window())
        boardCreation.setFixedSize(QSize(512,512))
        status = boardCreation.exec()
        if status == 1:
            self.datamanager.createBoard(boardCreation.title, boardCreation.desc)
            self.updateBoardsList()

    def acceptData(self, data):
        return super().acceptData(data)
    
    def open(self):
        wsize = QSize(500, 500)
        mainw: FramelessMainWindow = self.window()
        mainw.titleBar.maxBtn.hide()
        utils.setSizeCentered(self.window(), wsize)
        self.updateBoardsList()
# 42