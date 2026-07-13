#!/usr/bin/env python3
import argparse
import sys

from pathlib import Path
from shutil import get_terminal_size
from typing import Any
from xml.etree import ElementTree as ET

from colorama import Fore, Style, init


init(autoreset=True)

DEFAULT_LANGUAGE = "es"
SCRIPT_DIR = Path(__file__).resolve().parent


def resolve_input_path(file_name: str) -> Path:
    file_path = Path(file_name)
    return file_path if file_path.is_absolute() else Path.cwd() / file_path


def resolve_store_path(file_name: str) -> Path:
    file_path = Path(file_name)
    return file_path if file_path.is_absolute() else SCRIPT_DIR / file_path


def read_file(file_name: str) -> list[str]:
    file_path = resolve_input_path(file_name)

    if not file_path.is_file():
        raise FileNotFoundError(f"El archivo '{file_name}' no existe.")

    return [
        line.strip()
        for line in file_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def display(
    text: str,
    color: str = "white",
    *args: Any,
    **kwargs: Any,
) -> None:
    colors: dict[str, str] = {
        "black": Fore.BLACK,
        "red": Fore.RED,
        "green": Fore.GREEN,
        "yellow": Fore.YELLOW,
        "blue": Fore.BLUE,
        "magenta": Fore.MAGENTA,
        "cyan": Fore.CYAN,
        "white": Fore.WHITE,
    }

    selected_color = colors.get(color.lower(), Fore.WHITE)
    print(selected_color + text + Style.RESET_ALL, *args, **kwargs)


def create(syntax_file: Path) -> None:
    resume_text = "This is a personal python syntax specification"

    root = ET.Element("python_syntax")
    description = ET.SubElement(root, "description")

    ET.SubElement(
        description,
        "version",
        attrib={"version": "1.0.0"},
    )

    resume = ET.SubElement(description, "resume")
    resume.text = resume_text

    ET.SubElement(
        root,
        "rules",
        attrib={"language": "python"},
    )

    tree = ET.ElementTree(root)
    ET.indent(tree, space="    ")

    tree.write(
        syntax_file,
        encoding="utf-8",
        xml_declaration=True,
    )


def update(
    syntax_file: Path,
    rules_list: list[dict[str, str]],
) -> None:
    tree = ET.parse(syntax_file)
    root = tree.getroot()

    rules = root.find("rules")

    if rules is None:
        raise ValueError("No se encontró el elemento 'rules' en el XML.")

    for input_rule in rules_list:
        rule = ET.SubElement(
            rules,
            "rule",
            attrib={"id": "py-001"},
        )

        ET.SubElement(
            rule,
            "metadata",
            attrib={"language": input_rule["language"]},
        )

        rule_content = ET.SubElement(rule, "content")
        rule_content.text = input_rule["content"]

    ET.indent(tree, space="    ")

    tree.write(
        syntax_file,
        encoding="utf-8",
        xml_declaration=True,
    )


def create_or_update_xml(
    syntax_file: str,
    rules: list[dict[str, str]],
) -> None:
    syntax_path = resolve_store_path(syntax_file)

    if not syntax_path.exists():
        create(syntax_path)

    update(syntax_path, rules)


def create_list(
    input_list: list[str],
    language: str = DEFAULT_LANGUAGE,
) -> list[dict[str, str]]:
    return [
        {
            "content": element,
            "language": language,
        }
        for element in input_list
    ]


def truncate_text(
    text: str,
    prefix_width: int = 20,
    max_table_width: int = 80,
) -> str:
    terminal_width = get_terminal_size(fallback=(80, 24)).columns
    table_width = min(terminal_width, max_table_width)
    content_width = max(10, table_width - prefix_width)

    if len(text) <= content_width:
        return text

    return text[: content_width - 3] + "..."


def show_rules(syntax_file: str) -> None:
    syntax_path = resolve_store_path(syntax_file)

    if not syntax_path.exists():
        display("No hay reglas registradas todavía.", "yellow")
        return

    root = ET.parse(syntax_path).getroot()
    rules = root.find("rules")
    rule_elements = rules.findall("rule") if rules is not None else []

    if not rule_elements:
        display("No hay reglas registradas todavía.", "yellow")
        return

    display("\nRegla    | Idioma | Contenido", "green")

    for rule in rule_elements:
        metadata = rule.find("metadata")
        content = rule.find("content")

        language = (
            metadata.get("language", "?")
            if metadata is not None
            else "?"
        )
        text = (content.text or "").strip() if content is not None else ""
        text = truncate_text(text)

        display(f"[{rule.get('id', '?')}] ", "yellow", end="")
        display("| ", "green", end="")
        display(f"{language:^7}", "white", end="")
        display("| ", "green", end="")
        display(text, "cyan")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Comando para registrar reglas de sintaxis de Python."
    )

    parser.add_argument(
        "-f",
        type=str,
        help="Archivo de reglas para registrar.",
    )

    parser.add_argument(
        "-t",
        type=str,
        help="Texto de regla para registrar.",
    )

    parser.add_argument(
        "-s",
        action="store_true",
        help="Muestra las reglas registradas.",
    )

    args = parser.parse_args()

    try:
        if args.s:
            show_rules("python_syntax.xml")
            sys.exit(0)

        if args.f is not None and args.t is not None:
            display(
                "Solo se acepta un método de entrada.",
                "yellow",
            )
            sys.exit(1)

        rules: list[dict[str, str]] = []

        if args.f is not None:
            input_rules = read_file(args.f)
            rules = create_list(input_rules)

        elif args.t is not None:
            text = args.t.strip()

            if text:
                rules = create_list([text])

        else:
            display("Ingresa la regla", "blue")
            display("  >> ", "white", end="")

            user_input = input("").strip()

            if user_input:
                rules = create_list([user_input])

        if not rules:
            display("No se proporcionó ninguna regla válida.", "yellow")
            sys.exit(1)

        create_or_update_xml(
            "python_syntax.xml",
            rules,
        )

        sys.exit(0)

    except FileNotFoundError as error:
        display(str(error), "red")
        sys.exit(1)

    except ValueError as error:
        display(str(error), "red")
        sys.exit(1)

    except (KeyboardInterrupt, EOFError):
        print("\nOperación cancelada.")
        sys.exit(1)


if __name__ == "__main__":
    main()
