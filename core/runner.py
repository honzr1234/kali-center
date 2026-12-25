import subprocess
import threading
from typing import Callable, Sequence


class CommandRunner:
    """Handles execution of system commands without a shell and streams output."""

    @staticmethod
    def run_command(
        command: Sequence[str],
        output_callback: Callable[[str], None],
        on_finished: Callable[[int, str], None],
    ) -> None:
        if not command or isinstance(command, str):
            on_finished(1, "Command must be a non-empty list of arguments.")
            return

        def _execute() -> None:
            try:
                process = subprocess.Popen(
                    list(command),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    shell=False,
                    text=True,
                    bufsize=1,
                )

                full_output: list[str] = []
                assert process.stdout is not None
                for line in process.stdout:
                    output_callback(line)
                    full_output.append(line)

                process.wait()
                on_finished(process.returncode, "".join(full_output))
            except FileNotFoundError:
                on_finished(127, f"Command not found: {command[0]}")
            except Exception as exc:
                on_finished(1, str(exc))

        thread = threading.Thread(target=_execute, daemon=True)
        thread.start()
