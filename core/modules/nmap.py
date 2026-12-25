from core.runner import CommandRunner

class NmapModule:
    """Handles Nmap-specific configurations and logic."""
    
    def __init__(self):
        self.name = "Network Scanner (Nmap)"
        self.description = "Scan ports, detect OS, and identify services."

    def get_command(self, target: str, args: list) -> list:
        # Default arguments: -A (Aggressive), -T4 (Faster timing)
        default_args = ["-A", "-T4"]
        # Merge target and extra args
        return ["nmap"] + default_args + args + [target]

    def execute(self, target: str, extra_args: list, output_callback, on_finished):
        cmd = self.get_command(target, extra_args)
        CommandRunner.run_command(cmd, output_callback, on_finished)
