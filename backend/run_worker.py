"""Vision worker entry point: python backend/run_worker.py"""

import logging
import os
import time
from pathlib import Path

from app import create_app
from app.services.advisor.background import BackgroundRunner
from app.services.advisor.triggers import advise_changes, watch_sensors
from app.services.vision.frame_store import FrameStore
from app.services.vision.recorder import Recorder
from app.services.vision.result_store import ResultStore
from app.services.vision.webcam import Webcam
from app.services.vision.worker import VisionWorker


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app = create_app()
    directory = Path(app.config["STORAGE_DIR"]) / "frames"

    runner = BackgroundRunner(app)  # advice may wait for the language model: not in the loop

    # WORKER_NO_RECORD=1: show the live analysis only (camera positioning), store nothing
    no_record = os.environ.get("WORKER_NO_RECORD") == "1"

    with app.app_context():
        worker = VisionWorker(
            Webcam(app.config["CAMERA_INDEX"], app.config["CAMERA_FLIP"]),
            FrameStore(directory),
            ResultStore(directory),
            recorder=None
            if no_record
            else Recorder(
                Path(app.config["STORAGE_DIR"]) / "snapshots",
                on_changes=lambda changes, settings: runner.submit(
                    lambda: advise_changes(changes, settings)
                ),
            ),
            watch_sensors=None
            if no_record
            else (lambda settings: runner.submit(lambda: watch_sensors(settings))),
        )
        logging.info(
            "Vision worker started (camera %s%s). Press Ctrl+C to stop.",
            app.config["CAMERA_INDEX"],
            ", NOT recording" if no_record else "",
        )
        try:
            while True:
                time.sleep(worker.tick())
        except KeyboardInterrupt:
            pass
        finally:
            worker.close()
            runner.close()


if __name__ == "__main__":
    main()
