import shlex


class NmapModule:
    """Builds the Nmap command line for the GUI."""

    def get_command(self, target, options):
        # -sV: detect service versions. Every argument is shell-quoted.
        return shlex.join(["nmap", "-sV", *options, *target.split()])
