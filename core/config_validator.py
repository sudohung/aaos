"""
配置验证模块

使用 pydantic 验证配置
"""

from pydantic import BaseModel, Field, validator, ValidationError
from typing import Dict, List, Optional, Any
from pathlib import Path
import yaml


# ========== 配置模型 ==========

class LLMProviderConfig(BaseModel):
    """LLM 提供商配置"""
    base_url: str = Field(..., description="API 基础 URL")
    api_key: str = Field(..., description="API 密钥")
    models: Dict[str, str] = Field(default_factory=dict, description="可用模型")
    
    @validator('base_url')
    def validate_url(cls, v):
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL 必须以 http://或 https://开头')
        return v
    
    @validator('api_key')
    def validate_api_key(cls, v):
        if not v or len(v) < 10:
            raise ValueError('API Key 长度至少 10 个字符')
        return v


class DefaultConfig(BaseModel):
    """默认配置"""
    provider: str = Field(default="dashscope", description="默认提供商")
    model: str = Field(default="qwen3.5-plus", description="默认模型")
    timeout: int = Field(default=120, ge=10, le=600, description="超时时间 (秒)")
    max_retries: int = Field(default=3, ge=0, le=10, description="最大重试次数")


class LLMConfig(BaseModel):
    """LLM 配置"""
    dashscope: Optional[LLMProviderConfig] = None
    openai: Optional[LLMProviderConfig] = None
    default: DefaultConfig = Field(default_factory=DefaultConfig)


class AgentConfig(BaseModel):
    """Agent 配置"""
    name: str = Field(..., description="专家名称")
    backend: str = Field(default="direct", description="后端类型")
    model: str = Field(..., description="使用的模型")
    prompt_file: str = Field(..., description="Prompt 文件路径")
    timeout: int = Field(default=120, ge=10, le=600, description="超时时间")


class AgentsConfig(BaseModel):
    """Agents 配置"""
    planner: Optional[AgentConfig] = None
    researcher: Optional[AgentConfig] = None
    coder: Optional[AgentConfig] = None
    writer: Optional[AgentConfig] = None
    reviewer: Optional[AgentConfig] = None


# ========== 配置验证器 ==========

class ConfigurationValidator:
    """配置验证器"""
    
    def __init__(self, config_dir: str = None):
        self.config_dir = Path(config_dir) if config_dir else None
    
    def validate_llm_config(self, config_path: str = None) -> LLMConfig:
        """
        验证 LLM 配置
        
        参数:
            config_path: 配置文件路径
        
        返回:
            LLMConfig: 验证后的配置
        
        异常:
            ConfigurationValidationError: 验证失败
        """
        if config_path:
            path = Path(config_path)
        elif self.config_dir:
            path = self.config_dir / "llm.yaml"
        else:
            path = Path("/home/hung/.openclaw/workspace/multi-agent-system/config/llm.yaml")
        
        if not path.exists():
            raise FileNotFoundError(f"配置文件不存在：{path}")
        
        with open(path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)
        
        try:
            llm_config = LLMConfig(**config_data.get('llm', {}))
            
            # 验证默认模型是否存在
            if llm_config.dashscope:
                default_model = llm_config.default.model
                if default_model not in llm_config.dashscope.models:
                    print(f"⚠️ 警告：默认模型 {default_model} 不在可用模型列表中")
            
            return llm_config
        except ValidationError as e:
            raise ValueError(f"LLM 配置验证失败：{e}")
    
    def validate_agents_config(self, config_path: str = None) -> AgentsConfig:
        """
        验证 Agents 配置
        
        参数:
            config_path: 配置文件路径
        
        返回:
            AgentsConfig: 验证后的配置
        """
        if config_path:
            path = Path(config_path)
        elif self.config_dir:
            path = self.config_dir / "agents.yaml"
        else:
            # agents.yaml 可能不存在，使用默认
            return AgentsConfig()
        
        if not path.exists():
            print(f"⚠️ 配置文件不存在：{path}，使用默认配置")
            return AgentsConfig()
        
        with open(path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)
        
        try:
            agents_config = AgentsConfig(**config_data.get('agents', {}))
            return agents_config
        except ValidationError as e:
            raise ValueError(f"Agents 配置验证失败：{e}")
    
    def check_required_configs(self) -> Dict[str, bool]:
        """
        检查必需配置
        
        返回:
            Dict[str, bool]: 配置检查结果
        """
        results = {
            "llm_config": False,
            "llm_api_key": False,
            "prompts_dir": False,
            "memory_dir": False
        }
        
        # 检查 LLM 配置
        llm_path = Path("/home/hung/.openclaw/workspace/multi-agent-system/config/llm.yaml")
        results["llm_config"] = llm_path.exists()
        
        if results["llm_config"]:
            try:
                with open(llm_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    api_key = config.get('llm', {}).get('dashscope', {}).get('api_key', '')
                    results["llm_api_key"] = bool(api_key and len(api_key) > 10)
            except:
                pass
        
        # 检查 Prompts 目录
        prompts_dir = Path("/home/hung/.openclaw/workspace/multi-agent-system/prompts")
        results["prompts_dir"] = prompts_dir.exists() and len(list(prompts_dir.glob("*.md"))) > 0
        
        # 检查记忆目录
        memory_dir = Path("/home/hung/.openclaw/workspace/multi-agent-system/memory")
        results["memory_dir"] = memory_dir.exists()
        
        return results
    
    def print_config_status(self):
        """打印配置状态"""
        print("\n" + "="*60)
        print("📋 配置检查")
        print("="*60)
        
        results = self.check_required_configs()
        
        for config_name, exists in results.items():
            status = "✅" if exists else "❌"
            config_display = config_name.replace("_", " ").title()
            print(f"  {status} {config_display}")
        
        all_ok = all(results.values())
        
        print("\n" + "="*60)
        if all_ok:
            print("✅ 所有必需配置已就绪")
        else:
            missing = [k for k, v in results.items() if not v]
            print(f"⚠️ 缺少配置：{', '.join(missing)}")
        print("="*60)
        
        return all_ok


# ========== 便捷函数 ==========

def validate_all_configs():
    """验证所有配置"""
    validator = ConfigurationValidator()
    return validator.print_config_status()


def get_validated_llm_config() -> LLMConfig:
    """获取验证后的 LLM 配置"""
    validator = ConfigurationValidator()
    return validator.validate_llm_config()


# ========== 使用示例 ==========

if __name__ == "__main__":
    # 验证所有配置
    validate_all_configs()
    
    # 验证 LLM 配置
    try:
        llm_config = get_validated_llm_config()
        print(f"\n✅ LLM 配置验证通过")
        print(f"   默认模型：{llm_config.default.model}")
        print(f"   超时时间：{llm_config.default.timeout}秒")
    except Exception as e:
        print(f"\n❌ LLM 配置验证失败：{e}")
