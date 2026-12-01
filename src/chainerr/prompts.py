"""Zero-shot stance prompt. Same structure as the paper (statement, question, lettered options, one-word constraint); wording written fresh."""
from .data import LABELS


def stance_prompt(text, target):
    options = "".join(f"{letter}: {label}\n" for letter, label in zip("ABC", LABELS))
    return (f"Statement: {text}\n\n"
            f"What stance does the social media statement above take toward {target}?\n"
            f"{options}\n"
            "Answer with one word: for, against, or neutral.")
