"""
设置管理模块 - 负责应用程序设置的保存和加载
"""
import json
import os
from typing import Dict, Any, Optional
from config import AppConstants, ColorConfig


class SettingsManager:
    """设置管理器"""
    
    def __init__(self, config_file: str = None):
        """
        初始化设置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file or AppConstants.CONFIG_FILE
        self.settings = self._get_default_settings()
    
    def _get_default_settings(self) -> Dict[str, Any]:
        """获取默认设置"""
        return {
            "font_color": ColorConfig.DEFAULT_FONT_COLOR,
            "background_color": ColorConfig.DEFAULT_BACKGROUND_COLOR,
            "opacity": AppConstants.DEFAULT_OPACITY,
        }
    
    def load(self) -> Dict[str, Any]:
        """
        从文件加载设置
        
        Returns:
            设置字典
        """
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding='utf-8') as f:
                    self.settings = json.load(f)
            except Exception as e:
                print(f"加载设置失败: {e}")
                self.settings = self._get_default_settings()
        
        return self.settings
    
    def save(self) -> bool:
        """
        保存设置到文件
        
        Returns:
            保存是否成功
        """
        try:
            with open(self.config_file, "w", encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"保存设置失败: {e}")
            return False
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取设置项
        
        Args:
            key: 设置键
            default: 默认值
            
        Returns:
            设置值
        """
        return self.settings.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """
        设置配置项
        
        Args:
            key: 设置键
            value: 设置值
        """
        self.settings[key] = value
    
    def update(self, settings: Dict[str, Any]) -> None:
        """
        批量更新设置
        
        Args:
            settings: 设置字典
        """
        self.settings.update(settings)
    
    def save_window_geometry(self, x: int, y: int, width: int, height: int) -> None:
        """
        保存窗口几何信息
        
        Args:
            x: X坐标
            y: Y坐标
            width: 宽度
            height: 高度
        """
        self.settings["window_geometry"] = {
            "x": x,
            "y": y,
            "width": width,
            "height": height
        }
        self.save()
    
    def get_window_geometry(self) -> Optional[Dict[str, int]]:
        """
        获取窗口几何信息
        
        Returns:
            窗口几何信息字典
        """
        return self.settings.get("window_geometry")
