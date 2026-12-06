"""One command to reproduce the complete local proof of concept."""
from turnguard.synthetic import main as generate
from turnguard.experiment import run as experiment
from turnguard.challenge import run as challenge
from turnguard.reporting import main as report


if __name__ == "__main__":
    generate()
    experiment()
    challenge()
    report()
