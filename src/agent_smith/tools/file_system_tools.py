from pathlib import Path
import re
import os

class StringNotInFileException(Exception):
    """
    Raised when the exact string to be replaced is not found in the specified file.
    """
    pass

class EmptyOldStringException(Exception):
    """
    Raised when the string to be replaced is empty, since an empty string
    matches everywhere and cannot identify a single location to edit.
    """
    pass

def read_file(filepath: str, start_line: int, end_line: int) -> str:
    """
    Read a range of lines from a file, prefixed with line numbers.

    Each returned line has the format ``<line_number>: <line_content>``
    (similar to ``cat -n``). Line numbers are 1-indexed and the range is
    inclusive on both ends. The trailing newline of the output is stripped.

    Args:
        filepath: Path to the file to read. The final path component must
            contain a ``.`` (used as a heuristic to reject directories).
        start_line: First line to include (1-indexed, must be >= 1).
        end_line: Last line to include (inclusive, 1-indexed). If it exceeds
            the number of lines in the file, reading stops at end of file.

    Returns:
        The selected lines with line numbers, or a string starting with
        ``"Error:"`` if:
            - ``start_line`` is less than 1,
            - ``filepath`` does not look like a file,
            - the file does not exist,
            - no lines fall within the requested range (or the file is empty).
    """

    if start_line <= 0:
        return "Error: starting line must be at least 1"

    if "." not in filepath.split("/")[-1]:
        return "Error: Not a file"

    out: str = ""
    line_number: int = 1

    try:
        f = open(filepath, 'r')
    except FileNotFoundError:
        return "Error: FileNotFound double check path"

    for line_content in f: 
        if start_line <= line_number <= end_line:
            out += f"{line_number}: {line_content}"
        if line_number > end_line:
            break
        line_number += 1

    f.close()

    if out == "":
        return "Error: returned empty string no such lines exist or empty file "

    return out[:-1] if out[-1] == "\n" else out

def edit_file(filepath: str, old_str: str, new_str: str) -> bool:
    """
    Replace the first occurrence of an exact string in a file with a new string.

    Only the first occurrence is replaced; any later occurrences are left
    unchanged. The file is rewritten in place.

    Args:
        filepath: Path to the file to edit.
        old_str: The exact string to replace. Must not be empty.
        new_str: The string to replace it with.

    Returns:
        True if the replacement was made.

    Raises:
        EmptyOldStringException: If old_str is empty.
        FileNotFoundError: If the file does not exist.
        StringNotInFileException: If old_str is not found in the file.
    """

    if old_str == "":
        raise EmptyOldStringException("The string to be replaced is empty.")

    try:
        f = open(filepath, 'r')
    except FileNotFoundError:
        raise FileNotFoundError("No such file exists.")

    text: str = f.read()

    f.close()

    if old_str not in text:
        raise StringNotInFileException("The exact string is not within the file")

    text = text.replace(old_str, new_str, 1)

    with open(filepath, "w") as f:
        f.write(text)

    return True

def list_files(directory: str, pattern: str) -> str:
    """
    List the files directly inside a directory whose names match a regex.

    The search is not recursive and subdirectories are skipped. The pattern
    is applied to each file name (not the full path) with ``re.search``, so
    it may match anywhere in the name; use ``^`` and ``$`` to anchor it.

    Args:
        directory: Path to the directory to list.
        pattern: Regular expression that file names must match.

    Returns:
        The matching file names separated by newlines (in the order the
        filesystem yields them; empty string if none match), or a string
        starting with ``"Error:"`` if:
            - ``pattern`` is not a valid regular expression,
            - ``directory`` does not exist.
    """

    if not _is_valid_regex(pattern):
        return "Error: Invalid regular expresion."

    if not os.path.exists(directory):
        return "Error: Invalid Directory Path."

    res: str = "\n"

    raw_directory: Path = Path(directory)

    directory_files: list[str] = [item.name for item in raw_directory.iterdir() if item.is_file()]

    filtered: list[str] = []

    for item in directory_files:
        if re.search(pattern, item):
            filtered.append(item)


    return res.join(filtered)

def _is_valid_regex(pattern: str) -> bool:
    """
    Check whether a string is a valid regular expression.

    Args:
        pattern: The regular expression to compile.

    Returns:
        True if ``pattern`` compiles, False if it raises ``re.error``.
    """

    try:
        re.compile(pattern)
        return True
    except re.error:
        return False