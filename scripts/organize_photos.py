import argparse
from datetime import datetime
from pathlib import Path
import shutil
import sys

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic"}


def configure_stdio() -> None:
    """尽量确保标准输出使用 UTF-8，减少终端编码异常。"""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def get_file_date(file_path: Path) -> datetime:
    """获取文件修改时间作为归档基准日期。"""
    timestamp = file_path.stat().st_mtime
    return datetime.fromtimestamp(timestamp)


def resolve_unique_dest(dest_dir: Path, base_stem: str, suffix: str) -> Path:
    """若目标文件名已存在，自动追加后缀避免覆盖。"""
    candidate = dest_dir / f"{base_stem}{suffix}"
    index = 1
    while candidate.exists():
        candidate = dest_dir / f"{base_stem}_{index:02d}{suffix}"
        index += 1
    return candidate


def organize(source_dir: Path, dry_run: bool = True, move_mode: bool = False) -> None:
    if not source_dir.exists() or not source_dir.is_dir():
        print(f"[错误] 路径不存在或不是文件夹: {source_dir}")
        sys.exit(1)

    output_root = source_dir.parent / f"{source_dir.name}_已整理"
    images = sorted(
        [
            p
            for p in source_dir.iterdir()
            if p.is_file()
            and not p.name.startswith(".")
            and p.suffix.lower() in SUPPORTED_EXTS
        ],
        key=lambda p: p.stat().st_mtime,
    )

    if not images:
        print("未在指定目录中找到支持的图片文件。")
        return

    counters: dict[str, int] = {}
    month_folders: set[str] = set()
    mode_label = "预览模式 (Dry-Run)" if dry_run else ("移动归档" if move_mode else "复制归档")

    print(f"=== 开始执行 [{mode_label}]，共发现 {len(images)} 张图片 ===")
    print(f"目标输出目录: {output_root}\n")

    processed_count = 0
    for img in images:
        dt = get_file_date(img)
        month_folder = dt.strftime("%Y-%m")
        date_prefix = dt.strftime("%Y%m%d")
        month_folders.add(month_folder)

        counters[date_prefix] = counters.get(date_prefix, 0) + 1
        seq = counters[date_prefix]
        base_stem = f"{date_prefix}_{seq:03d}"
        ext = img.suffix.lower()

        dest_dir = output_root / month_folder
        dest_path = resolve_unique_dest(dest_dir, base_stem, ext)
        rel_display = f"{month_folder}/{dest_path.name}"

        print(f"  {img.name}  ->  {rel_display}")

        if not dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)
            if move_mode:
                shutil.move(str(img), str(dest_path))
            else:
                shutil.copy2(img, dest_path)
            processed_count += 1

    print("\n=== 执行汇总 ===")
    print(f"月份文件夹数: {len(month_folders)}")
    if dry_run:
        print(f"预计处理文件数: {len(images)}")
    else:
        print(f"成功处理文件数: {processed_count}")
    print(f"存储路径: {output_root}")


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="按日期自动归档并重命名图片")
    parser.add_argument("source_dir", help="需要整理的源图片文件夹路径")
    parser.add_argument("--dry-run", action="store_true", help="仅预览变更，不实际读写文件")
    parser.add_argument("--move", action="store_true", help="移动原文件而非复制（默认保留原文件）")
    args = parser.parse_args()

    organize(Path(args.source_dir).expanduser().resolve(), args.dry_run, args.move)


if __name__ == "__main__":
    main()