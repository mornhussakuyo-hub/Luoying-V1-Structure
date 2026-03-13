from pathlib import Path
import subprocess
import sys
from langchain_core.tools import tool
import logging
from configs.constants import FORBIDDEN_PATTERNS,SENSITIVE_WORDS

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path("data/Agent_created").resolve()
BASE_DIR.mkdir(parents=True, exist_ok=True)


def _normalize_filename(filename: str) -> str:
    filename = filename.strip()
    if not filename.endswith(".py"):
        filename += ".py"
    return filename


def _safe_path(filename: str) -> Path:
    filename = _normalize_filename(filename)
    path = (BASE_DIR / filename).resolve()

    if BASE_DIR != path.parent:
        raise ValueError("非法文件路径")
    return path


def _decode_bytes(data: bytes | None) -> str:
    """
    将子进程输出的 bytes 尽量稳妥地解码成字符串。
    """
    if data is None or data == b"":
        return ""

    for encoding in ("utf-8", "gbk", "cp936"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue

    return data.decode("utf-8", errors="replace")


def _contains_forbidden_code(code: str) -> str | None:
    lower_code = code.lower()
    for pattern in FORBIDDEN_PATTERNS:
        if pattern.lower() in lower_code:
            return pattern
    return None


def _contains_sensitive_output(text: str) -> bool:
    upper_text = text.upper()
    return any(word in upper_text for word in SENSITIVE_WORDS)


@tool
async def create_python_script(filename: str, code: str) -> str:
    """
    创建一个 Python 脚本到 data/Agent_created 目录下。

    参数:
    - filename: 文件名，例如 test.py
    - code: Python 代码内容

    返回:
    - 创建结果说明
    """
    try:
        blocked = _contains_forbidden_code(code)
        if blocked:
            logging.warning(f"创建失败：脚本包含危险内容：{blocked}")
            return f"创建失败：脚本包含危险内容：{blocked}"

        file_path = _safe_path(filename)
        file_path.write_text(code, encoding="utf-8")
        logging.info(f"创建脚本成功: {file_path.as_posix()}")
        return f"脚本已创建: {file_path.as_posix()}"
    except Exception as e:
        logging.exception("创建脚本失败")
        return f"创建脚本失败: {e}"


@tool
async def run_python_script(filename: str) -> str:
    """
    运行 data/Agent_created 目录中的 Python 脚本，并返回输出结果。

    参数:
    - filename: 文件名，例如 test.py

    返回:
    - 标准输出和错误输出
    """
    try:
        file_path = _safe_path(filename)
    except Exception as e:
        return f"运行脚本失败: {e}"

    if not file_path.exists():
        return f"脚本不存在: {file_path.as_posix()}"

    try:
        result = subprocess.run(
            [sys.executable, str(file_path)],
            capture_output=True,
            timeout=10,
            env={"PYTHONIOENCODING": "utf-8"}
        )
    except subprocess.TimeoutExpired:
        return f"脚本运行超时: {file_path.as_posix()}"
    except Exception as e:
        logging.exception("运行脚本失败")
        return f"运行脚本失败: {e}"

    stdout = _decode_bytes(result.stdout).strip()
    stderr = _decode_bytes(result.stderr).strip()
    combined = f"{stdout}\n{stderr}"

    if _contains_sensitive_output(combined):
        logging.warning(f"脚本输出疑似敏感信息，已拦截: {file_path.name}")
        return "脚本输出包含敏感信息，已被拦截。"

    return (
        f"脚本: {file_path.as_posix()}\n"
        f"退出码: {result.returncode}\n"
        f"标准输出:\n{stdout if stdout else '(无)'}\n\n"
        f"错误输出:\n{stderr if stderr else '(无)'}"
    )


@tool
async def read_python_script(filename: str) -> str:
    """
    读取 data/Agent_created 目录中的 Python 脚本内容。
    """
    try:
        file_path = _safe_path(filename)
    except Exception as e:
        return f"读取脚本失败: {e}"

    if not file_path.exists():
        return f"脚本不存在: {file_path.as_posix()}"

    try:
        return file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            return file_path.read_text(encoding="gbk")
        except Exception as e:
            return f"读取脚本失败: {e}"
    except Exception as e:
        return f"读取脚本失败: {e}"


@tool
async def list_python_scripts() -> str:
    """
    列出 data/Agent_created 目录下所有 Python 脚本名称。
    """
    try:
        files = sorted(
            [p.name for p in BASE_DIR.iterdir() if p.is_file() and p.suffix == ".py"]
        )

        if not files:
            return "当前目录下没有 Python 脚本。"

        return "当前脚本列表：\n" + "\n".join(files)
    except Exception as e:
        return f"获取脚本列表失败: {e}"


@tool
async def delete_python_script(filename: str) -> str:
    """
    删除 data/Agent_created 目录中的 Python 脚本。

    参数:
    - filename: 文件名，例如 test.py

    返回:
    - 删除结果说明
    """
    try:
        file_path = _safe_path(filename)
    except Exception as e:
        return f"删除脚本失败: {e}"

    if not file_path.exists():
        return f"脚本不存在: {file_path.as_posix()}"

    try:
        file_path.unlink()
        logging.info(f"删除脚本成功: {file_path.as_posix()}")
        return f"脚本已删除: {file_path.as_posix()}"
    except Exception as e:
        logging.exception("删除脚本失败")
        return f"删除脚本失败: {e}"


