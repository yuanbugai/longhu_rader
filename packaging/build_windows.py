"""构建 Windows 独立便携包。

用法（在已安装 PyInstaller 的 Windows Python 下）：
    py -3.14 packaging/build_windows.py

输出：
    release/LonghuRadar-Windows/               解压后的便携目录
    release/LonghuRadar-Windows-Portable.zip   可直接发给其他 Windows 电脑的压缩包
"""

from __future__ import annotations

import shutil
import sqlite3
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "release"
PACKAGE_NAME = "LonghuRadar-Windows"
PACKAGE_DIR = RELEASE / PACKAGE_NAME
ZIP_PATH = RELEASE / f"{PACKAGE_NAME}-Portable.zip"

README_TEXT = """龙虎游资成本雷达 · Windows 便携版 v1.1.0
========================================

一、启动（本机模式）
  1. 把压缩包完整解压到有写入权限的文件夹（不要直接在压缩包里运行）。
     不要把 LonghuRadar.exe 单独拷走；_internal 文件夹是它运行所需的依赖库。
  2. 双击“启动龙虎雷达.bat”或 LonghuRadar.exe。
     浏览器会自动打开 http://127.0.0.1:8765/ 。
     右上角不会再出现手机二维码；本版本默认只监听本机，不向局域网/公网开放。
  3. 首次运行若 Windows SmartScreen 提示“已保护你的电脑”，
     可点击“更多信息”→“仍要运行”。

二、本次更新
  - 股票详情页全屏显示；游资席位成本在左、走势图在右。
  - 顶部实时股价每 8 秒刷新，同时保留数据日收盘价。
  - 资金流向按日展示超大单 / 大单 / 中单 / 小单净额，以及每日总流入、总流出和最新分档明细。
  - 均线 MA5 / 10 / 20 / 30 / 60 与 MACD 规则化参考建议已移到详情页上方。
  - 均线/MACD 在外部日K接口异常时会自动改用本机实时/研究 K 线缓存，避免“技术指标暂时不可用”。
  - 首页新增“建议偏多持有”技术面筛选列表，按热度排序，可点击打开个股。
  - 新增“彩田路”：华泰证券深圳彩田路证券营业部；“紫阳东路”作为“作手新一”的兼称显示，不重复统计。
  - 多席位成本卡片改为叠放，支持左右箭头、圆点或触屏左右滑动切换，图表同步切换。
  - 新增“对子顶警告”：实时检测当日最高价的尾号对子/重复对子/镜像对子，达到近20日高点时给强警告；属民间盘口说法。
  - 新增“盘中股价异动”：展示分钟涨速、振幅、换手、量比、成交额，以及快速拉升/跳水、涨跌停触碰/打开事件。
  - 股票详情页新增分时图（价格/均价/分钟成交量/异动标记），并入“盘中股价异动”区域。
  - 股票详情页“均线与 MACD 参考”下方新增日K线蜡烛图：90 根前复权日K，叠加 MA5 / MA10 / MA20 / MA30 / MA60 五条均线与成交量；每根蜡烛标注龙虎榜席位净买入/净卖出（红▲/绿▼），下方叠加近 60 个交易日资金流入/流出柱；鼠标悬停可查看当日涨跌幅、开高低收、振幅、成交量、龙虎榜席位买卖净额、当日资金流入流出与主力净额。
  - 首页统计卡片下方新增常驻“快速搜索股票”输入条，滚动时吸附在顶部；与“知名游资热门股”面板内的搜索框双向同步，并显示当前匹配数量。
  - 个股详情把知名游资席位成本卡片移到日K图上方；原股价折线替换为 90 根日K，并将选中席位的 FIFO/净额加权成本线与买卖标记叠加到图上。点击有龙虎榜记录的蜡烛可打开浮窗，查看该日全部席位及买入、卖出、净额。
  - 个股详情把知名游资席位成本卡片与日K图合并为同一区块：每张席位卡片直接展示逐笔席位明细表（不再折叠），下方紧接日K图；切换席位或成本口径时明细与成本线同步刷新。
  - 盘中出现新的价格异动时，右下角弹出热点股提示卡片，点击可直接进入该股详情；提示为全局监控。
  - 支持浏览器后台系统通知：点击顶栏“开启后台通知”并授权后，网页切到后台或最小化时，新异动会弹出系统通知，点击可直达个股详情。
  - 首页“建议偏多持有”上方新增“单日盘中异动”列表：汇总东方财富盘口异动，只显示当前窗口热门股，按最新异动时间排序，30秒自动刷新。
  - 首页新增“盘中买卖提示”双窗口：强势一致（涨幅≥4%、距日高≤1.2%、不破分时均价、主力净流入）提示买入；分歧回落（最高涨幅≥4%、自日高回落≥2.5%、回吐涨幅≥45%、跌破均价且主力净流出）提示卖出；资金流来自新浪财经，约每分钟刷新。
  - 新增“我的持仓”页面：可添加、修改、删除自己的持仓（代码、数量、成本），估算持仓市值、浮动盈亏、今日盈亏、仓位与前三大集中度，并结合盘口价格结构与主力资金流给出持仓强势/冲高回落提示；数据保存在本机 data/holdings.json。
  - 我的持仓支持“截图同步”：上传券商持仓截图，调用 Windows 10/11 自带 OCR 识别代码、数量和成本，在可编辑核对表中确认后合并或覆盖导入；截图仅在本机处理，不会上传云端。对同花顺等只显示名称的持仓页，会根据识别到的现价与名称自动反查股票/ETF 代码，反查不到的行会提示手动补齐。

三、数据与自动更新
  - 所有历史数据保存在本目录的 data 文件夹；升级软件时保留 data 即可。
  - 应用打开时：工作日 17:35、19:40、21:20（北京时间）自动同步。
  - 应用关闭时：双击“安装每日自动更新.bat”注册 Windows 计划任务，
    之后工作日 17:50、20:15、21:50 会自动同步；当天数据已完整时自动跳过。
  - 移除计划任务：双击“移除每日自动更新.bat”。
  - 计划任务日志：data\\sync_task.log

四、互联网访问
  本版本暂未开启公网/手机远程访问。后续部署公网 HTTPS 服务器后，
  手机可通过浏览器访问；现在的软件已预留配对码鉴权接口，部署时再接入。

五、实时涨跌概率（可选，本机研究环境）
  - 目录内附 research\\probability（研究模型、缓存数据、扩展覆盖行情和 live_worker.py）。
  - 该功能需要本机安装 Python 3.14 以及以下依赖：
      py -3.14 -m pip install -r research\\probability\\requirements-live.txt
  - 启动软件时，如果检测到 Python 3.14 环境，会自动启动概率 worker；
    也可以双击“启动概率实时服务.bat”手动启动。页面每 15 秒轮询一次。
  - 实时概率覆盖软件内全部热门股与龙虎榜股票，并保留原 100 只研究股票池
    （当前数据约 708 只，停牌/无最新行情股票不生成概率）。
    原研究池以外的股票会在卡片上标注“扩展覆盖 · 模型外推”。
  - 模型样本外没有可靠方向优势，页面会同时显示区间、样本外指标与风险提示，
    不构成投资建议；如不需要该功能，可用 --no-probability-worker 参数关闭。

六、风险提示
  - 成本、剩余持仓与胜率都是基于公开龙虎榜的估算，不构成投资建议。

数据来源：东方财富公开龙虎榜、腾讯证券日K行情（东方财富备用）。
"""


def run(command: list[str]) -> None:
    print(">", " ".join(str(item) for item in command), flush=True)
    subprocess.run(command, check=True)


def write_crlf(src: Path, dst: Path) -> None:
    text = src.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\n", "\r\n")
    dst.write_bytes(text.encode("ascii"))


def backup_database(dst: Path) -> None:
    src_db = ROOT / "data" / "lhb_radar.db"
    if not src_db.exists():
        raise SystemExit(f"没有找到数据库：{src_db}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(str(src_db))
    target = sqlite3.connect(str(dst))
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()


def build_executable() -> Path:
    dist_dir = ROOT / "build" / "pyinstaller_dist"
    work_dir = ROOT / "build" / "pyinstaller"
    spec_dir = ROOT / "build"
    dist_dir.mkdir(parents=True, exist_ok=True)
    icon = ROOT / "assets" / "longhu.ico"
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--name",
        "LonghuRadar",
        "--version-file",
        str(ROOT / "packaging" / "version_info.txt"),
        "--icon",
        str(icon),
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(spec_dir),
        "--add-data",
        f"{ROOT / 'web'};web",
        "--add-data",
        f"{ROOT / 'lhb' / 'roster_default.json'};lhb",
        str(ROOT / "app.py"),
    ]
    run(command)
    exe = dist_dir / "LonghuRadar" / "LonghuRadar.exe"
    if not exe.exists():
        raise SystemExit("PyInstaller 没有生成 LonghuRadar.exe")
    return exe.parent


def main() -> int:
    app_dir = build_executable()
    if PACKAGE_DIR.exists():
        shutil.rmtree(PACKAGE_DIR)
    PACKAGE_DIR.mkdir(parents=True)
    (PACKAGE_DIR / "data").mkdir()
    for item in app_dir.iterdir():
        target = PACKAGE_DIR / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)

    assets_dir = ROOT / "packaging" / "windows"
    for source in assets_dir.iterdir():
        if not source.is_file():
            continue
        target = PACKAGE_DIR / source.name
        if source.suffix.lower() == ".bat":
            write_crlf(source, target)
        else:
            shutil.copy2(source, target)

    (PACKAGE_DIR / "使用说明.txt").write_text("\ufeff" + README_TEXT, encoding="utf-8")
    backup_database(PACKAGE_DIR / "data" / "lhb_radar.db")
    roster_source = ROOT / "data" / "famous_seats.json"
    if not roster_source.exists():
        roster_source = ROOT / "lhb" / "roster_default.json"
    shutil.copy2(roster_source, PACKAGE_DIR / "data" / "famous_seats.json")
    (PACKAGE_DIR / "data" / "sync_task.log").write_text("", encoding="utf-8")

    research_source = ROOT / "research" / "probability"
    if research_source.exists():
        research_target = PACKAGE_DIR / "research" / "probability"
        research_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            research_source,
            research_target,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "live_state", "*.tmp"),
        )

    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(PACKAGE_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, arcname=str(Path(PACKAGE_NAME) / path.relative_to(PACKAGE_DIR)))

    size_mb = ZIP_PATH.stat().st_size / (1024 * 1024)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[OK] {ZIP_PATH} ({size_mb:.1f} MB) at {stamp}")
    print(f"[OK] portable folder: {PACKAGE_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
