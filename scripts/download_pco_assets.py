import re
import shutil
import sys
from argparse import ArgumentParser, Namespace
from datetime import date
from pathlib import Path
from typing import Callable, Literal, Optional

import autochecklist
from args import ReccArgs
from autochecklist import Messenger, TaskModel, TaskStatus
from config import Config
from external_services import PlanningCenterClient
from lib import AssetManager, ReccDependencyProvider, SimplifiedMessengerSettings


class DownloadAssetsArgs(ReccArgs):
    NAME = "download_pco_assets"
    DESCRIPTION = "This script will download the assets from today's plan in Planning Center Online."

    def __init__(self, args: Namespace, error: Callable[[str], None]) -> None:
        super().__init__(args, error)
        self.dry_run: bool = args.dry_run
        self.delete: bool = args.delete

    @classmethod
    def set_up_parser(cls, parser: ArgumentParser) -> None:
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Detect available assets without actually downloading any.",
        )
        parser.add_argument(
            "--delete",
            action="store_true",
            help="Delete outdated assets before downloading new ones.",
        )
        return super().set_up_parser(parser)


class DownloadAssetsConfig(Config):
    def __init__(
        self,
        args: ReccArgs,
        profile: Optional[str] = None,
        strict: bool = False,
        allow_multiple_only_for_testing: bool = False,
    ) -> None:
        self._args = args
        super().__init__(
            args,
            profile=profile,
            strict=strict,
            allow_multiple_only_for_testing=allow_multiple_only_for_testing,
        )

    # Don't error out even if assets are missing.
    # That way, this script can be used as a fallback in case the MCR setup
    # script gets stuck due to missing assets but the user wants to keep
    # working.

    @property
    def if_livestream_announcements_vid_missing(self) -> Literal["ok", "warn", "error"]:
        result = super().if_livestream_announcements_vid_missing
        if result == "error":
            result = "warn"
        return result

    @property
    def if_live_announcements_vid_missing(self) -> Literal["ok", "warn", "error"]:
        result = super().if_live_announcements_vid_missing
        if result == "error":
            result = "warn"
        return result

    @property
    def if_sermon_notes_missing(self) -> Literal["ok", "warn", "error"]:
        return "warn"


def delete_old_videos(
    args: DownloadAssetsArgs, config: Config, messenger: Messenger
) -> None:
    def extract_date(name: str) -> Optional[date]:
        pattern = "([0-9]{4})-(0[1-9]|1[0-2])-([0-3][0-9])"
        m = re.search(pattern, name)
        if not m:
            return None
        try:
            year = int(m[1])
            month = int(m[2])
            day = int(m[3])
            return date(year, month, day)
        except:
            return None

    def is_past(p: Path) -> bool:
        d = extract_date(p.name)
        return d is not None and d < config.start_time.date()

    def sorted_by_date(names: list[str]) -> list[str]:
        return sorted(names, key=lambda name: extract_date(name) or name)

    if not args.delete:
        messenger.log_status(
            TaskStatus.SKIPPED,
            "Use the --delete command-line argument to enable this step.",
        )
        return

    messenger.log_status(TaskStatus.RUNNING, "Looking for files to delete")
    d = "[0-9]"
    pattern = f"*{d}{d}{d}{d}-{d}{d}-{d}{d}*"
    candidates = config.assets_by_service_dir.glob(pattern)
    candidates = [p for p in candidates if p.is_file() and is_past(p)]
    if not candidates:
        messenger.log_status(TaskStatus.DONE, "Nothing found to delete")
        return
    file_or_files = "file" if len(candidates) == 1 else "files"
    messenger.log_status(
        TaskStatus.RUNNING,
        f"Waiting for confirmation to delete {len(candidates)} {file_or_files}",
    )
    candidate_names = ",\n".join(sorted_by_date([p.name for p in candidates]))
    ok = messenger.input_bool(
        prompt=f"Delete the following files?\n\n{candidate_names}",
        title=f"Delete {len(candidates)} {file_or_files}?",
    )
    if not ok:
        raise ValueError(f"User declined to delete {file_or_files}")
    for p in candidates:
        dest = config.archived_assets_dir.joinpath(p.name)
        if not dest.parent.exists():
            dest.parent.mkdir()
        shutil.move(src=p, dst=dest)
    messenger.log_status(
        TaskStatus.DONE, f"Deleted {len(candidates)} old {file_or_files}"
    )


def download_PCO_assets(
    args: DownloadAssetsArgs,
    config: DownloadAssetsConfig,
    client: PlanningCenterClient,
    messenger: Messenger,
    manager: AssetManager,
):
    pco_plan = client.find_plan_by_date(config.start_time.date())
    attachments = client.find_attachments(pco_plan.id)
    download_plan = manager.plan_downloads(attachments=attachments, messenger=messenger)
    if args.dry_run:
        messenger.log_debug("Skipping downloading assets: dry run.")
        msg = "\n".join(
            [f"* {a.filename}: {d}" for (a, d) in download_plan.downloads.items()]
        )
        messenger.log_status(TaskStatus.DONE, msg)
        return
    results = manager.execute_plan(
        plan=download_plan,
        pco_client=client,
        messenger=messenger,
    )
    msg = "\n".join([f"* {a.filename}: {res}" for (a, res) in results.items()])
    messenger.log_status(TaskStatus.DONE, msg)


def main(
    args: DownloadAssetsArgs,
    config: DownloadAssetsConfig,
    dep: ReccDependencyProvider,
) -> None:
    tasks = TaskModel(
        name="main",
        subtasks=[
            TaskModel(
                name="delete_old_videos",
                description=f"Delete outdated videos from {config.assets_by_service_dir.as_posix()}.",
            ),
            TaskModel(
                name="download_PCO_assets",
                description="Failed to download assets.",
                only_auto=True,
                prerequisites={"delete_old_videos"},
            ),
        ],
    )
    autochecklist.run(
        args=args,
        config=config,
        dependency_provider=dep,
        tasks=tasks,
        module=sys.modules[__name__],
    )


if __name__ == "__main__":
    args = DownloadAssetsArgs.parse(sys.argv)
    config = DownloadAssetsConfig(args)
    msg = SimplifiedMessengerSettings(
        log_file=config.download_assets_log,
        script_name="Download PCO Assets",
        description=DownloadAssetsArgs.DESCRIPTION,
        show_statuses_by_default=True,
    )
    dependency_provider = ReccDependencyProvider(
        args=args, config=config, messenger=msg
    )
    main(args, config, dependency_provider)
