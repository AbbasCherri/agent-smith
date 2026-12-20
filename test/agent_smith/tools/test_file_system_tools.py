import pytest

from agent_smith.tools.file_system_tools import edit_file, list_files, read_file


def make_file(tmp_path, name: str, content: str) -> str:
    path = tmp_path / name
    path.write_text(content)
    return str(path)


# ---------- read_file ----------

def test_read_full_range(tmp_path):
    p = make_file(tmp_path, "a.txt", "one\ntwo\nthree\n")
    assert read_file(p, 1, 3) == "1: one\n2: two\n3: three"


def test_read_single_line(tmp_path):
    p = make_file(tmp_path, "a.txt", "one\ntwo\nthree\n")
    assert read_file(p, 2, 2) == "2: two"


def test_read_middle_slice_inclusive(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb\nc\nd\n")
    assert read_file(p, 2, 3) == "2: b\n3: c"


def test_read_end_beyond_eof_is_clamped(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb\n")
    assert read_file(p, 1, 100) == "1: a\n2: b"


def test_read_no_trailing_newline(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb")
    assert read_file(p, 1, 2) == "1: a\n2: b"


def test_read_empty_file(tmp_path):
    p = make_file(tmp_path, "a.txt", "")
    assert read_file(p, 1, 1) in ("", ) or read_file(p, 1, 1).startswith("Error")


def test_read_start_beyond_eof(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\n")
    result = read_file(p, 5, 6)
    assert result == "" or result.startswith("Error")


def test_read_start_after_end_is_error(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb\n")
    assert read_file(p, 2, 1).startswith("Error")


def test_read_start_below_one_is_error(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb\n")
    assert read_file(p, 0, 1).startswith("Error")


def test_read_missing_file(tmp_path):
    assert read_file(str(tmp_path / "nope.txt"), 1, 1).startswith("Error")


def test_read_directory(tmp_path):
    assert read_file(str(tmp_path), 1, 1).startswith("Error")


def test_read_does_not_modify_file(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb\n")
    read_file(p, 1, 2)
    assert (tmp_path / "a.txt").read_text() == "a\nb\n"


# ---------- edit_file ----------

def test_edit_single_match(tmp_path):
    p = make_file(tmp_path, "a.txt", "hello world\n")
    assert edit_file(p, "world", "there") is True
    assert (tmp_path / "a.txt").read_text() == "hello there\n"


def test_edit_replaces_only_first_match(tmp_path):
    p = make_file(tmp_path, "a.txt", "x y x y x\n")
    assert edit_file(p, "x", "z") is True
    assert (tmp_path / "a.txt").read_text() == "z y x y x\n"


def test_edit_no_match_raises_and_leaves_file_unchanged(tmp_path):
    p = make_file(tmp_path, "a.txt", "hello\n")
    with pytest.raises(Exception, match=r".+"):
        edit_file(p, "absent", "x")
    assert (tmp_path / "a.txt").read_text() == "hello\n"


def test_edit_multiline_old_str(tmp_path):
    p = make_file(tmp_path, "a.txt", "a\nb\nc\n")
    assert edit_file(p, "a\nb", "X") is True
    assert (tmp_path / "a.txt").read_text() == "X\nc\n"


def test_edit_empty_new_str_deletes(tmp_path):
    p = make_file(tmp_path, "a.txt", "keep remove keep\n")
    assert edit_file(p, " remove", "") is True
    assert (tmp_path / "a.txt").read_text() == "keep keep\n"


def test_edit_empty_old_str_raises(tmp_path):
    p = make_file(tmp_path, "a.txt", "abc\n")
    with pytest.raises(Exception, match=r".+"):
        edit_file(p, "", "x")
    assert (tmp_path / "a.txt").read_text() == "abc\n"


def test_edit_missing_file_raises(tmp_path):
    with pytest.raises(Exception, match=r".+"):
        edit_file(str(tmp_path / "nope.txt"), "a", "b")


def test_edit_directory_raises(tmp_path):
    with pytest.raises(Exception, match=r".+"):
        edit_file(str(tmp_path), "a", "b")


def test_edit_regex_metacharacters_are_literal(tmp_path):
    p = make_file(tmp_path, "a.txt", "a.*b (c)\n")
    assert edit_file(p, ".*b (c)", "[ok]") is True
    assert (tmp_path / "a.txt").read_text() == "a[ok]\n"


def test_edit_unicode_preserved(tmp_path):
    p = make_file(tmp_path, "a.txt", "héllo wörld ✓\n")
    assert edit_file(p, "wörld", "monde") is True
    assert (tmp_path / "a.txt").read_text() == "héllo monde ✓\n"


# ---------- list_files ----------

def test_list_matches_pattern_only(tmp_path):
    make_file(tmp_path, "a.py", "")
    make_file(tmp_path, "b.py", "")
    make_file(tmp_path, "c.txt", "")
    assert set(list_files(str(tmp_path), r".*\.py").splitlines()) == set(["a.py", "b.py"])


def test_list_match_all(tmp_path):
    make_file(tmp_path, "a.py", "")
    make_file(tmp_path, "c.txt", "")
    assert set(list_files(str(tmp_path), ".*").splitlines()) == set(["a.py", "c.txt"])


def test_list_exact_file_name(tmp_path):
    make_file(tmp_path, "a.py", "")
    make_file(tmp_path, "b.py", "")
    assert set(list_files(str(tmp_path), r"a\.py").splitlines()) == set(["a.py"])


def test_list_file_name_prefix_regex(tmp_path):
    make_file(tmp_path, "test_a.py", "")
    make_file(tmp_path, "test_b.py", "")
    make_file(tmp_path, "other.py", "")
    assert set(list_files(str(tmp_path), r"test_.*").splitlines()) == set(["test_a.py", "test_b.py"])


def test_list_character_class_and_alternation(tmp_path):
    make_file(tmp_path, "a1.py", "")
    make_file(tmp_path, "a2.md", "")
    make_file(tmp_path, "b3.txt", "")
    assert set(list_files(str(tmp_path), r"a\d\.(py|md)").splitlines()) == set(["a1.py", "a2.md"])


def test_list_file_name_is_not_substring_match(tmp_path):
    make_file(tmp_path, "abc.py", "")
    assert list_files(str(tmp_path), r"b\.py") == ""


def test_list_nonexistent_file_name_is_empty(tmp_path):
    make_file(tmp_path, "a.py", "")
    assert list_files(str(tmp_path), r"missing\.py") == ""


def test_list_no_matches_is_empty(tmp_path):
    make_file(tmp_path, "a.py", "")
    assert list_files(str(tmp_path), r".*\.md") == ""


def test_list_invalid_regex(tmp_path):
    make_file(tmp_path, "a.py", "")
    assert list_files(str(tmp_path), "[").startswith("Error")


def test_list_nonexistent_directory(tmp_path):
    assert list_files(str(tmp_path / "nope"), ".*").startswith("Error")


def test_list_not_recursive_and_excludes_dirs(tmp_path):
    make_file(tmp_path, "top.py", "")
    sub = tmp_path / "sub.py"
    sub.mkdir()
    (sub / "inner.py").write_text("")
    lines = set(list_files(str(tmp_path), r".*\.py").splitlines())
    assert lines == {"top.py"}
