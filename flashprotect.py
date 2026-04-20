# flashbang_protector_clean.py
# 干净版本 - 无UI干扰，只显示完整保护图片
# 添加了启动配置界面
# 添加暂停功能

import sys
import time
import json
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageGrab
from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QWidget, 
                            QVBoxLayout, QSystemTrayIcon, QMenu, QAction,
                            QDialog, QPushButton, QSlider, QSpinBox, 
                            QHBoxLayout, QGroupBox, QFormLayout, QCheckBox,
                            QLineEdit, QFileDialog, QMessageBox, QTabWidget,
                            QDoubleSpinBox)
from PyQt5.QtCore import (Qt, QTimer, QPropertyAnimation, QRect, 
                         QPoint, pyqtSignal, QObject, QThread, QEasingCurve)
from PyQt5.QtGui import QPixmap, QIcon, QPainter, QColor, QFont, QPalette, QBrush
import warnings
warnings.filterwarnings('ignore')

class ConfigDialog(QDialog):
    """配置对话框"""
    config_saved = pyqtSignal(dict)  # 配置保存信号
    
    def __init__(self, current_config=None, parent=None):
        super().__init__(parent)
        self.current_config = current_config or {}
        self.saved_config = None
        self.init_ui()
        self.load_current_config()
        
    def init_ui(self):
        """初始化配置界面"""
        self.setWindowTitle("闪光弹保护器 - 配置")
        self.setWindowIcon(QIcon(self.create_icon()))
        self.setFixedSize(500, 400)
        
        # 创建主布局
        main_layout = QVBoxLayout()
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        
        # 基本设置选项卡
        self.create_basic_tab()
        
        # 高级设置选项卡
        self.create_advanced_tab()
        
        # 关于选项卡
        self.create_about_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        self.save_btn = QPushButton("保存并启动")
        self.save_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px 16px;")
        self.save_btn.clicked.connect(self.save_config)
        button_layout.addWidget(self.save_btn)
        
        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)
        
    def create_basic_tab(self):
        """创建基本设置选项卡"""
        basic_tab = QWidget()
        layout = QVBoxLayout()
        
        # 保护图片设置
        image_group = QGroupBox("保护图片设置")
        image_layout = QFormLayout()
        
        self.image_path_edit = QLineEdit()
        self.image_path_edit.setPlaceholderText("选择保护图片（留空使用白色背景）")
        image_layout.addRow("图片路径:", self.image_path_edit)
        
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_image)
        image_layout.addRow("", browse_btn)
        
        self.use_white_bg_check = QCheckBox("使用纯白色背景（不使用图片）")
        self.use_white_bg_check.stateChanged.connect(self.on_use_white_changed)
        image_layout.addRow("", self.use_white_bg_check)
        
        # 图片预览
        self.image_preview = QLabel()
        self.image_preview.setFixedSize(200, 150)
        self.image_preview.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setText("图片预览")
        image_layout.addRow("预览:", self.image_preview)
        
        image_group.setLayout(image_layout)
        layout.addWidget(image_group)
        
        # 保护效果设置
        effect_group = QGroupBox("保护效果设置")
        effect_layout = QFormLayout()
        
        # 保护时间设置 - 使用滑动条和数字输入框组合
        time_layout = QHBoxLayout()
        
        # 滑块控件
        self.fade_time_slider = QSlider(Qt.Horizontal)
        self.fade_time_slider.setRange(1, 1000)  # 0.01秒到10.00秒，放大100倍
        self.fade_time_slider.setSingleStep(1)
        self.fade_time_slider.setPageStep(10)
        self.fade_time_slider.setTickPosition(QSlider.TicksBelow)
        self.fade_time_slider.setTickInterval(100)  # 每1秒一个刻度
        self.fade_time_slider.valueChanged.connect(self.on_slider_value_changed)
        
        # 数值输入框
        self.fade_time_spin = QDoubleSpinBox()
        self.fade_time_spin.setRange(0.01, 10.00)  # 0.01秒到10.00秒
        self.fade_time_spin.setDecimals(2)  # 两位小数
        self.fade_time_spin.setSuffix(" 秒")
        self.fade_time_spin.setSingleStep(0.1)  # 步长0.1秒
        self.fade_time_spin.setAccelerated(True)
        self.fade_time_spin.valueChanged.connect(self.on_spin_value_changed)
        
        time_layout.addWidget(self.fade_time_slider)
        time_layout.addWidget(self.fade_time_spin)
        effect_layout.addRow("保护时间:", time_layout)
        
        # 保护时间示例说明
        example_label = QLabel("示例: 0.1秒=快速闪烁, 0.5秒=短保护, 2.0秒=标准保护, 5.0秒=长保护")
        example_label.setStyleSheet("font-size: 10px; color: #666;")
        effect_layout.addRow("", example_label)
        
        effect_group.setLayout(effect_layout)
        layout.addWidget(effect_group)
        
        basic_tab.setLayout(layout)
        self.tab_widget.addTab(basic_tab, "基本设置")
        
    def create_advanced_tab(self):
        """创建高级设置选项卡"""
        advanced_tab = QWidget()
        layout = QVBoxLayout()
        
        # 检测设置
        detect_group = QGroupBox("检测设置")
        detect_layout = QFormLayout()
        
        # 检测灵敏度
        sensitivity_layout = QHBoxLayout()
        self.sensitivity_slider = QSlider(Qt.Horizontal)
        self.sensitivity_slider.setRange(1, 10)  # 1-10级
        self.sensitivity_slider.setSingleStep(1)
        self.sensitivity_slider.setTickPosition(QSlider.TicksBelow)
        self.sensitivity_slider.setTickInterval(1)
        self.sensitivity_slider.valueChanged.connect(self.update_sensitivity_label)
        
        self.sensitivity_label = QLabel("中等")
        self.sensitivity_label.setFixedWidth(50)
        
        sensitivity_layout.addWidget(self.sensitivity_slider)
        sensitivity_layout.addWidget(self.sensitivity_label)
        detect_layout.addRow("检测灵敏度:", sensitivity_layout)
        
        # 检测频率
        freq_layout = QHBoxLayout()
        self.freq_spin = QSpinBox()
        self.freq_spin.setRange(10, 200)  # 10-200Hz
        self.freq_spin.setSuffix(" Hz")
        self.freq_spin.setValue(100)
        freq_layout.addWidget(self.freq_spin)
        freq_layout.addStretch()
        detect_layout.addRow("检测频率:", freq_layout)
        
        # 冷却时间
        cooldown_layout = QHBoxLayout()
        self.cooldown_spin = QDoubleSpinBox()
        self.cooldown_spin.setRange(0.1, 5.0)  # 0.1-5.0秒
        self.cooldown_spin.setDecimals(1)
        self.cooldown_spin.setSuffix(" 秒")
        self.cooldown_spin.setValue(0.5)
        cooldown_layout.addWidget(self.cooldown_spin)
        cooldown_layout.addStretch()
        detect_layout.addRow("触发冷却:", cooldown_layout)
        
        detect_group.setLayout(detect_layout)
        layout.addWidget(detect_group)
        
        # 性能设置
        perf_group = QGroupBox("性能设置")
        perf_layout = QFormLayout()
        
        self.show_fps_check = QCheckBox("在控制台显示FPS")
        self.show_fps_check.setChecked(True)
        perf_layout.addRow("", self.show_fps_check)
        
        perf_group.setLayout(perf_layout)
        layout.addWidget(perf_group)
        
        advanced_tab.setLayout(layout)
        self.tab_widget.addTab(advanced_tab, "高级设置")
        
    def create_about_tab(self):
        """创建关于选项卡"""
        about_tab = QWidget()
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel("CS闪光弹自动亮度保护器")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 版本信息
        version_label = QLabel("版本: 2.2 (纯净无干扰版)")
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # 功能说明
        info_text = """
        <h3>功能介绍:</h3>
        <p>• 实时监测屏幕亮度变化</p>
        <p>• 自动检测闪光弹效果</p>
        <p>• 显示保护画面防止屏幕过亮</p>
        <p>• 鼠标穿透，不影响游戏操作</p>
        <p>• 可自定义保护时间和图片</p>
        <p>• 支持暂停/恢复检测功能</p>
        
        <h3>使用说明:</h3>
        <p>1. 在"基本设置"中选择保护图片和设置保护时间</p>
        <p>2. 在"高级设置"中调整检测参数</p>
        <p>3. 点击"保存并启动"开始保护</p>
        <p>4. 程序运行后可在系统托盘控制</p>
        
        <h3>快捷键:</h3>
        <p>• Ctrl+T: 测试保护效果</p>
        <p>• Ctrl+P: 暂停/恢复检测</p>
        <p>• Ctrl+R: 重新配置</p>
        <p>• Ctrl+Q: 退出程序</p>
        """
        
        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        info_label.setStyleSheet("padding: 10px;")
        layout.addWidget(info_label)
        
        layout.addStretch()
        about_tab.setLayout(layout)
        self.tab_widget.addTab(about_tab, "关于")
        
    def create_icon(self):
        """创建程序图标"""
        icon_pixmap = QPixmap(32, 32)
        icon_pixmap.fill(Qt.transparent)
        painter = QPainter(icon_pixmap)
        painter.setBrush(QColor(0, 150, 255))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(4, 4, 24, 24)
        painter.end()
        return QIcon(icon_pixmap)
        
    def browse_image(self):
        """浏览图片文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择保护图片",
            "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if file_path:
            self.image_path_edit.setText(file_path)
            self.update_image_preview(file_path)
            
    def update_image_preview(self, image_path):
        """更新图片预览"""
        try:
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    200, 150, 
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
                self.image_preview.setPixmap(scaled_pixmap)
        except:
            self.image_preview.setText("预览失败")
            
    def on_use_white_changed(self, state):
        """使用白色背景复选框状态改变"""
        if state == Qt.Checked:
            self.image_path_edit.setEnabled(False)
            self.image_preview.setText("白色背景")
        else:
            self.image_path_edit.setEnabled(True)
    
    def on_slider_value_changed(self, value):
        """滑块值改变时更新数值输入框"""
        # 滑块值除以100得到实际秒数
        actual_value = value / 100.0
        # 阻塞信号，避免循环触发
        self.fade_time_spin.blockSignals(True)
        self.fade_time_spin.setValue(round(actual_value, 2))
        self.fade_time_spin.blockSignals(False)
    
    def on_spin_value_changed(self, value):
        """数值输入框值改变时更新滑块"""
        # 数值乘以100得到滑块值
        slider_value = int(value * 100)
        # 阻塞信号，避免循环触发
        self.fade_time_slider.blockSignals(True)
        self.fade_time_slider.setValue(slider_value)
        self.fade_time_slider.blockSignals(False)
            
    def update_sensitivity_label(self, value):
        """更新灵敏度标签"""
        sensitivities = {
            1: "最低", 2: "很低", 3: "较低", 4: "低",
            5: "中等", 6: "较高", 7: "高", 8: "很高", 9: "最高", 10: "极灵敏"
        }
        label = sensitivities.get(value, "中等")
        self.sensitivity_label.setText(label)
        
    def load_current_config(self):
        """加载当前配置"""
        if not self.current_config:
            return
            
        # 加载图片路径
        if 'image_path' in self.current_config:
            self.image_path_edit.setText(self.current_config.get('image_path', ''))
            if self.current_config.get('image_path'):
                self.update_image_preview(self.current_config['image_path'])
                
        # 加载保护时间
        fade_time = self.current_config.get('fade_duration', 3000) / 1000.0
        self.fade_time_spin.setValue(fade_time)
        
        # 加载灵敏度
        sensitivity = self.current_config.get('sensitivity', 5)
        self.sensitivity_slider.setValue(sensitivity)
        
        # 加载检测频率
        check_interval = self.current_config.get('check_interval', 0.01)
        freq = int(1 / check_interval)
        self.freq_spin.setValue(freq)
        
        # 加载冷却时间
        cooldown = self.current_config.get('cooldown', 0.5)
        self.cooldown_spin.setValue(cooldown)
        
        # 加载其他设置
        self.show_fps_check.setChecked(self.current_config.get('show_fps', True))
        
    def save_config(self):
        """保存配置"""
        # 获取保护时间（毫秒）
        fade_time_seconds = self.fade_time_spin.value()
        fade_time_ms = int(fade_time_seconds * 1000)
        
        config = {
            'image_path': self.image_path_edit.text() if not self.use_white_bg_check.isChecked() else "",
            'fade_duration': fade_time_ms,  # 毫秒
            'sensitivity': self.sensitivity_slider.value(),
            'check_interval': 1.0 / self.freq_spin.value(),
            'cooldown': self.cooldown_spin.value(),
            'show_fps': self.show_fps_check.isChecked()
        }
        
        # 验证图片路径
        if config['image_path'] and not os.path.exists(config['image_path']):
            QMessageBox.warning(self, "警告", f"图片文件不存在:\n{config['image_path']}")
            return
            
        # 验证保护时间
        if fade_time_ms < 10:  # 小于0.01秒
            QMessageBox.warning(self, "警告", "保护时间不能小于0.01秒")
            return
        if fade_time_ms > 10000:  # 大于10秒
            QMessageBox.warning(self, "警告", "保护时间不能大于10秒")
            return
            
        # 保存配置到文件
        self.save_config_to_file(config)
        
        # 保存配置到实例变量
        self.saved_config = config
        
        # 发送配置保存信号
        self.config_saved.emit(config)
        self.accept()
        
    def save_config_to_file(self, config):
        """保存配置到文件"""
        try:
            config_dir = Path.home() / ".flashbang_protector"
            config_dir.mkdir(exist_ok=True)
            
            config_file = config_dir / "config.json"
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def get_saved_config(self):
        """获取保存的配置"""
        return self.saved_config

class FlashbangDetector(QThread):
    """闪光弹检测线程"""
    flashbang_detected = pyqtSignal(float, float)  # 平均亮度, 白色像素比例
    detection_info = pyqtSignal(str)  # 检测信息
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.running = True
        self.paused = False
        self.brightness_threshold = 240
        self.white_pixel_ratio = 0.8
        self.check_interval = 0.01
        self.detection_area = None
        self.last_trigger_time = 0
        self.cooldown = 0.5
        self.frame_count = 0
        self.last_fps_time = time.time()
        self.fps_frames = 0
        
    def set_config(self, sensitivity, check_interval, cooldown):
        """设置检测参数"""
        self.check_interval = check_interval
        self.cooldown = cooldown
        
        # 根据灵敏度调整阈值
        if sensitivity <= 3:  # 低灵敏度
            self.brightness_threshold = 250
            self.white_pixel_ratio = 0.9
        elif sensitivity <= 7:  # 中等灵敏度
            self.brightness_threshold = 240
            self.white_pixel_ratio = 0.8
        else:  # 高灵敏度
            self.brightness_threshold = 230
            self.white_pixel_ratio = 0.7
            
    def set_detection_area(self, area):
        """设置检测区域"""
        self.detection_area = area
        
    def pause(self):
        """暂停检测"""
        self.paused = True
        
    def resume(self):
        """恢复检测"""
        self.paused = False
        
    def is_paused(self):
        """检测是否暂停"""
        return self.paused
    
    def _detect_flashbang_fast(self):
        """快速检测闪光弹效果"""
        try:
            # 使用bbox参数截取指定区域
            screenshot = ImageGrab.grab(bbox=self.detection_area)
            
            # 进一步缩小图片以提高检测速度
            small_img = screenshot.resize(
                (max(screenshot.width // 16, 1), 
                 max(screenshot.height // 16, 1)),
                Image.NEAREST
            )
            
            # 转换为灰度图
            gray_img = small_img.convert('L')
            pixels = np.array(gray_img, dtype=np.uint8)
            
            # 计算白色像素比例
            white_pixels = np.sum(pixels > 200)
            white_ratio = white_pixels / pixels.size
            
            # 计算平均亮度
            avg_brightness = np.mean(pixels)
            
            return True, avg_brightness, white_ratio
            
        except Exception as e:
            return False, 0, 0
    
    def run(self):
        """检测线程主循环"""
        print("检测线程启动...")
        while self.running:
            try:
                if not self.paused and self.detection_area:
                    success, avg_brightness, white_ratio = self._detect_flashbang_fast()
                    
                    if success:
                        # 计算FPS
                        self.fps_frames += 1
                        current_time = time.time()
                        if current_time - self.last_fps_time >= 1.0:
                            fps = self.fps_frames
                            self.fps_frames = 0
                            self.last_fps_time = current_time
                            if self.frame_count % 100 == 0:  # 每100帧打印一次
                                status = "暂停" if self.paused else ("保护中" if self.parent().is_adjusting else "监控中")
                                print(f"\r亮度:{avg_brightness:3.0f} 白色:{white_ratio:.0%} 状态:{status} FPS:{fps:.0f}", end="")
                        
                        # 检查触发条件
                        can_trigger = (
                            not self.paused and
                            current_time - self.last_trigger_time >= self.cooldown and
                            avg_brightness > self.brightness_threshold and 
                            white_ratio > self.white_pixel_ratio
                        )
                        
                        if can_trigger:
                            self.last_trigger_time = current_time
                            self.flashbang_detected.emit(avg_brightness, white_ratio)
                    
                    self.frame_count += 1
                elif self.paused:
                    # 暂停状态下显示状态
                    if time.time() - self.last_fps_time >= 1.0:
                        print(f"\r状态: 已暂停，按Ctrl+P恢复检测", end="")
                        time.sleep(0.5)  # 暂停时降低CPU占用
                        continue
                
                time.sleep(self.check_interval)
            except Exception as e:
                print(f"检测线程错误: {e}")
                time.sleep(0.1)
    
    def stop(self):
        """停止检测线程"""
        self.running = False
        self.wait(1000)

class FlashbangProtector(QMainWindow):
    """CS闪光弹自动亮度保护器 - 纯净版（无UI干扰）"""
    
    def __init__(self, config=None):
        super().__init__()
        
        # 加载配置
        self.config = config or self.load_default_config()
        
        # 核心参数配置
        self.image_path = self.config.get('image_path')
        self.fade_duration = self.config.get('fade_duration', 3000)  # 淡出持续时间(ms)
        self.show_fps = self.config.get('show_fps', True)
        
        # 状态变量
        self.is_adjusting = False
        self.is_paused = False
        self.alpha_value = 0.0
        self.screen_width = 0
        self.screen_height = 0
        self.detection_area = None
        
        # 检测器
        self.detector = None
        self.detection_count = 0
        
        # 系统托盘
        self.tray_icon = None
        
        # 动画
        self.animation = None
        
        self.init_ui()
        self.init_detector()
        
    def load_default_config(self):
        """加载默认配置"""
        return {
            'image_path': None,
            'fade_duration': 3000,
            'sensitivity': 5,
            'check_interval': 0.01,
            'cooldown': 0.5,
            'show_fps': True
        }
        
    def init_ui(self):
        """初始化UI界面 - 纯净无干扰"""
        print("正在初始化UI...")
        
        # 获取屏幕尺寸
        screen = QApplication.primaryScreen().geometry()
        self.screen_width = screen.width()
        self.screen_height = screen.height()
        
        print(f"屏幕分辨率: {self.screen_width}x{self.screen_height}")
        
        # 设置窗口属性 - 实现鼠标穿透
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool |
            Qt.WindowTransparentForInput  # 鼠标穿透
        )
        
        # 设置透明背景
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        
        # 设置窗口位置和大小
        self.setGeometry(0, 0, self.screen_width, self.screen_height)
        print(f"窗口大小: {self.width()}x{self.height()}")
        
        # 创建中心部件
        central_widget = QWidget(self)
        central_widget.setAttribute(Qt.WA_TranslucentBackground, True)
        central_widget.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setCentralWidget(central_widget)
        
        # 创建布局
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建图片标签 - 占满整个窗口
        self.image_label = QLabel(self)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setAttribute(Qt.WA_TranslucentBackground, True)
        self.image_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.image_label)
        
        # 加载保护图片
        self.load_protection_image()
        
        # 初始设置为完全透明
        self.setWindowOpacity(0.0)
        
        # 设置检测区域
        self.set_detection_area()
        
        print("UI初始化完成 - 纯净无干扰模式")
    
    def load_protection_image(self):
        """加载保护图片 - 确保完整显示"""
        print("正在加载保护图片...")
        try:
            if not self.image_path or not os.path.exists(self.image_path):
                # 创建白色背景图片
                pixmap = QPixmap(self.screen_width, self.screen_height)
                pixmap.fill(Qt.white)
                self.image_label.setPixmap(pixmap)
                print("使用白色背景")
            else:
                # 加载图片文件
                pixmap = QPixmap(self.image_path)
                if pixmap.isNull():
                    raise Exception("图片加载失败")
                
                print(f"已加载保护图片: {self.image_path}")
                print(f"原始尺寸: {pixmap.width()}x{pixmap.height()}")
                
                # 方法1：等比缩放填充
                scaled_pixmap = pixmap.scaled(
                    self.screen_width, 
                    self.screen_height,
                    Qt.KeepAspectRatioByExpanding,
                    Qt.SmoothTransformation
                )
                
                # 如果缩放后图片大于屏幕，进行居中裁剪
                if scaled_pixmap.width() > self.screen_width or scaled_pixmap.height() > self.screen_height:
                    x = (scaled_pixmap.width() - self.screen_width) // 2
                    y = (scaled_pixmap.height() - self.screen_height) // 2
                    scaled_pixmap = scaled_pixmap.copy(x, y, self.screen_width, self.screen_height)
                
                self.image_label.setPixmap(scaled_pixmap)
                print(f"显示尺寸: {scaled_pixmap.width()}x{scaled_pixmap.height()}")
                
        except Exception as e:
            print(f"加载图片失败: {e}，使用白色背景")
            pixmap = QPixmap(self.screen_width, self.screen_height)
            pixmap.fill(Qt.white)
            self.image_label.setPixmap(pixmap)
    
    def set_detection_area(self):
        """设置检测区域"""
        left = int(self.screen_width * 0.3)
        top = int(self.screen_height * 0.3)
        right = int(self.screen_width * 0.7)
        bottom = int(self.screen_height * 0.7)
        
        self.detection_area = (left, top, right, bottom)
        print(f"检测区域: {self.detection_area}")
        
    def init_detector(self):
        """初始化检测器"""
        self.detector = FlashbangDetector()
        self.detector.setParent(self)  # 设置父对象，方便访问状态
        
        # 设置检测器参数
        sensitivity = self.config.get('sensitivity', 5)
        check_interval = self.config.get('check_interval', 0.01)
        cooldown = self.config.get('cooldown', 0.5)
        self.detector.set_config(sensitivity, check_interval, cooldown)
        
        self.detector.set_detection_area(self.detection_area)
        self.detector.flashbang_detected.connect(self.on_flashbang_detected)
        self.detector.detection_info.connect(self.update_status)
        print("检测器初始化完成")
    
    def on_flashbang_detected(self, avg_brightness, white_ratio):
        """闪光弹检测到时的处理"""
        if self.is_paused:
            return
            
        self.detection_count += 1
        current_time = time.strftime('%H:%M:%S')
        
        print(f"\n#{self.detection_count} 触发保护 (时间: {current_time})")
        print(f"亮度: {avg_brightness:.0f}, 白色像素: {white_ratio:.0%}")
        
        # 在主线程中显示保护
        QTimer.singleShot(0, self.show_protection)
    
    def show_protection(self):
        """显示保护效果 - 完整图片无干扰"""
        if self.is_adjusting or self.is_paused:
            return
            
        self.is_adjusting = True
        
        # 停止现有动画
        if self.animation:
            self.animation.stop()
        
        # 立即设置为不透明，显示完整图片
        self.setWindowOpacity(1.0)
        
        # 如果保护时间小于10毫秒，直接完成
        if self.fade_duration < 10:
            self.on_fade_complete()
            return
            
        # 启动淡出动画
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(self.fade_duration)
        self.animation.setStartValue(1.0)
        self.animation.setEndValue(0.0)
        self.animation.setEasingCurve(QEasingCurve.OutQuad)
        self.animation.finished.connect(self.on_fade_complete)
        self.animation.start()
    
    def on_fade_complete(self):
        """淡出完成"""
        self.is_adjusting = False
        self.setWindowOpacity(0.0)
        
    def toggle_pause(self):
        """切换暂停状态"""
        if not self.detector:
            return
            
        self.is_paused = not self.is_paused
        
        if self.is_paused:
            self.detector.pause()
            print("\n检测已暂停")
            if self.tray_icon:
                self.tray_icon.setToolTip("CS闪光弹保护器 - 已暂停")
        else:
            self.detector.resume()
            print("\n检测已恢复")
            if self.tray_icon:
                self.tray_icon.setToolTip("CS闪光弹保护器 - 运行中")
                
        # 更新托盘菜单
        self.update_tray_menu()
        
    def is_protection_paused(self):
        """获取暂停状态"""
        return self.is_paused
    
    def update_status(self, info):
        """更新状态信息"""
        # 控制台输出状态
        pass
        
    def create_tray_icon(self):
        """创建系统托盘图标 - 仅提供控制功能"""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            print("系统托盘不可用")
            return
            
        try:
            # 创建托盘图标
            self.tray_icon = QSystemTrayIcon(self)
            
            # 创建一个简单的图标
            icon_pixmap = QPixmap(32, 32)
            icon_pixmap.fill(Qt.transparent)
            painter = QPainter(icon_pixmap)
            painter.setBrush(QColor(0, 150, 255))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(4, 4, 24, 24)
            painter.end()
            
            icon = QIcon(icon_pixmap)
            self.tray_icon.setIcon(icon)
            self.tray_icon.setToolTip("CS闪光弹保护器 - 运行中")
            
            # 创建托盘菜单
            self.create_tray_menu()
            
            self.tray_icon.show()
            print("系统托盘图标已创建")
            
        except Exception as e:
            print(f"创建系统托盘失败: {e}")
    
    def create_tray_menu(self):
        """创建托盘菜单"""
        if not self.tray_icon:
            return
            
        tray_menu = QMenu()
        
        # 暂停/恢复
        self.pause_action = QAction("暂停检测", self)
        self.pause_action.triggered.connect(self.toggle_pause)
        tray_menu.addAction(self.pause_action)
        
        # 测试保护
        test_action = QAction("测试保护效果", self)
        test_action.triggered.connect(self.show_protection)
        tray_menu.addAction(test_action)
        
        # 状态信息
        status_action = QAction(f"检测次数: {self.detection_count}", self)
        status_action.setEnabled(False)
        self.status_action = status_action
        tray_menu.addAction(status_action)
        
        # 当前配置信息
        fade_time = self.fade_duration / 1000.0
        config_action = QAction(f"保护时间: {fade_time:.2f}秒", self)
        config_action.setEnabled(False)
        tray_menu.addAction(config_action)
        
        # 暂停状态
        pause_status = QAction("状态: 运行中", self)
        pause_status.setEnabled(False)
        self.pause_status_action = pause_status
        tray_menu.addAction(pause_status)
        
        tray_menu.addSeparator()
        
        # 重新配置
        reconfigure_action = QAction("重新配置", self)
        reconfigure_action.triggered.connect(self.show_config_dialog)
        tray_menu.addAction(reconfigure_action)
        
        # 退出
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.close_app)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        
    def update_tray_menu(self):
        """更新托盘菜单"""
        if not self.tray_icon or not self.tray_icon.contextMenu():
            return
            
        menu = self.tray_icon.contextMenu()
        for action in menu.actions():
            if action is self.pause_action:
                # 更新暂停/恢复菜单文本
                if self.is_paused:
                    action.setText("恢复检测")
                else:
                    action.setText("暂停检测")
            elif action.text().startswith("检测次数"):
                # 更新检测次数
                action.setText(f"检测次数: {self.detection_count}")
            elif action.text().startswith("保护时间"):
                # 更新保护时间
                fade_time = self.fade_duration / 1000.0
                action.setText(f"保护时间: {fade_time:.2f}秒")
            elif action.text().startswith("状态"):
                # 更新状态
                if self.is_paused:
                    action.setText("状态: 已暂停")
                else:
                    action.setText("状态: 运行中")
    
    def on_tray_icon_activated(self, reason):
        """托盘图标被激活时更新菜单"""
        if reason in [QSystemTrayIcon.Context, QSystemTrayIcon.DoubleClick]:
            self.update_tray_menu()
    
    def show_config_dialog(self):
        """显示配置对话框"""
        # 保存当前暂停状态
        was_paused = self.is_paused
        if not was_paused and self.detector and self.detector.isRunning():
            self.toggle_pause()  # 暂停检测
        
        # 显示配置对话框
        config_dialog = ConfigDialog(self.config, self)
        config_dialog.config_saved.connect(self.restart_with_config)
        config_dialog.exec_()
        
        # 如果之前没有暂停，恢复检测
        if not was_paused and self.detector and self.detector.is_paused:
            self.toggle_pause()  # 恢复检测
        
    def restart_with_config(self, new_config):
        """使用新配置重启保护器"""
        print("重新配置保护器...")
        
        # 更新配置
        self.config = new_config
        self.image_path = self.config.get('image_path')
        self.fade_duration = self.config.get('fade_duration', 3000)
        self.show_fps = self.config.get('show_fps', True)
        
        # 重新加载保护图片
        self.load_protection_image()
        
        # 重启检测器
        self.restart_detector()
        
        # 保存配置
        self.save_config()
        
    def restart_detector(self):
        """重启检测器"""
        if self.detector:
            self.detector.stop()
        
        self.init_detector()
        if self.detector:
            self.detector.start()
            
    def save_config(self):
        """保存配置到文件"""
        try:
            config_dir = Path.home() / ".flashbang_protector"
            config_dir.mkdir(exist_ok=True)
            
            config_file = config_dir / "config.json"
            with open(config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            print(f"配置已保存: {config_file}")
        except Exception as e:
            print(f"保存配置失败: {e}")
            
    def close_app(self):
        """关闭应用程序"""
        self.stop_protector()
        QApplication.quit()
    
    def stop_protector(self):
        """停止保护器"""
        print("\n正在停止保护器...")
        
        if self.detector:
            print("停止检测线程...")
            self.detector.stop()
        
        if self.tray_icon:
            self.tray_icon.hide()
        
        print(f"保护器已停止，共检测到 {self.detection_count} 次闪光")
        print("=" * 50)
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        self.stop_protector()
        event.accept()
    
    def start_protection(self):
        """启动保护"""
        fade_time_seconds = self.fade_duration / 1000.0
        
        print("=" * 50)
        print("CS闪光弹自动亮度保护器（纯净无干扰版）")
        print("=" * 50)
        print(f"保护图片: {self.image_path or '白色背景'}")
        print(f"保护时间: {fade_time_seconds:.2f}秒")
        print(f"屏幕分辨率: {self.screen_width}x{self.screen_height}")
        print(f"检测区域: 中心区域 (30%-70%)")
        print(f"检测频率: {1/self.detector.check_interval:.0f}Hz")
        print(f"显示模式: 全屏纯净，无UI干扰")
        print(f"鼠标穿透: 已启用")
        print("-" * 50)
        print("按 Ctrl+T 测试保护效果")
        print("按 Ctrl+P 暂停/恢复检测")
        print("按 Ctrl+R 重新配置")
        print("按 Ctrl+Q 退出程序")
        print("-" * 50)
        
        print("启动保护器...")
        
        # 创建托盘图标
        self.create_tray_icon()
        
        # 显示窗口
        self.show()
        
        # 启动检测器
        if self.detector:
            self.detector.start()
            print("检测线程已启动")
        
        print("保护器运行中...")
        print("控制台实时显示检测状态")
        print("系统托盘图标提供控制功能")
        print("-" * 50)
    
    def mousePressEvent(self, event):
        """鼠标按下事件 - 完全穿透"""
        event.ignore()
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件 - 完全穿透"""
        event.ignore()
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件 - 完全穿透"""
        event.ignore()
    
    def keyPressEvent(self, event):
        """按键事件 - 提供一些控制"""
        if event.key() == Qt.Key_T and event.modifiers() == Qt.ControlModifier:
            # Ctrl+T 测试保护
            self.show_protection()
        elif event.key() == Qt.Key_P and event.modifiers() == Qt.ControlModifier:
            # Ctrl+P 暂停/恢复
            self.toggle_pause()
        elif event.key() == Qt.Key_R and event.modifiers() == Qt.ControlModifier:
            # Ctrl+R 重新配置
            self.show_config_dialog()
        elif event.key() == Qt.Key_Q and event.modifiers() == Qt.ControlModifier:
            # Ctrl+Q 退出
            self.close_app()
        else:
            super().keyPressEvent(event)

def check_dependencies():
    """检查依赖包"""
    try:
        import subprocess
        import sys
        
        packages = ['pillow', 'numpy', 'pyqt5']
        
        print("检查依赖包...")
        for package in packages:
            try:
                if package == 'pillow':
                    __import__('PIL')
                elif package == 'pyqt5':
                    __import__('PyQt5')
                else:
                    __import__(package)
                print(f"✓ {package} 已安装")
            except ImportError:
                print(f"✗ {package} 未安装，正在安装...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", package, '-i', 'https://pypi.tuna.tsinghua.edu.cn/simple'])
                print(f"✓ {package} 安装完成")
        
        return True
        
    except Exception as e:
        print(f"依赖检查失败: {e}")
        print("\n请手动安装依赖:")
        print("pip install pillow numpy pyqt5")
        return False

def load_config():
    """加载配置文件"""
    try:
        config_file = Path.home() / ".flashbang_protector" / "config.json"
        if config_file.exists():
            with open(config_file, 'r') as f:
                return json.load(f)
    except:
        pass
    return None

def main():
    """主函数"""
    # 检查依赖
    if not check_dependencies():
        exit(1)
    
    # 创建应用
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("CS闪光弹保护器")
    
    # 尝试加载现有配置
    saved_config = load_config()
    
    # 显示配置对话框
    config_dialog = ConfigDialog(saved_config)
    
    # 保存对话框的配置结果
    dialog_result_config = None
    
    def on_config_saved(config):
        """配置保存回调函数"""
        nonlocal dialog_result_config
        dialog_result_config = config
    
    config_dialog.config_saved.connect(on_config_saved)
    
    # 执行对话框
    if config_dialog.exec_() == QDialog.Accepted:
        # 用户点击了保存并启动
        config = dialog_result_config
        
        # 检查配置是否为None
        if not config:
            print("错误: 配置为空，程序退出")
            sys.exit(1)
    else:
        # 用户取消，退出程序
        print("用户取消配置，程序退出")
        sys.exit(0)
    
    # 检查图片是否存在
    if config.get('image_path') and not os.path.exists(config['image_path']):
        print(f"警告: 图片文件 '{config['image_path']}' 不存在，将使用白色背景")
        config['image_path'] = None
    
    # 创建保护器
    protector = FlashbangProtector(config=config)
    
    # 启动保护
    protector.start_protection()
    
    # 运行应用
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()