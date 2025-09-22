from functions.get_files_info import (
    get_files_info,
    get_file_content,
    write_file,
    run_python_file,
)


def run_test(path: tuple, testable):
    print(f"Result for {path}:")
    for line in testable(*path).split("\n"):
        print(f"    {line}")
    print()


for directory in [".", "pkg", "/bin", "../"]:
    run_test((directory,), get_files_info)

for directory in [
    "lorem.txt",
    "main.py",
    "pkg/calculator.py",
    "/bin/cat",
    "pkg/does_not_exist.py",
]:
    run_test((directory,), get_file_content)

for test_case in [
    ("lorem.txt", "wait, this isn't lorem ipsum"),
    ("pkg/morelorem.txt", "lorem ipsum dolor sit amet"),
    ("/tmp/temp.txt", "this should not be allowed"),
]:
    run_test(test_case, write_file)

for test_case in [
    ("main.py",),
    ("main.py", ["3 + 5"]),
    ("tests.py",),
    ("../main.py",),
    ("nonexistent.py",),
]:
    run_test(test_case, run_python_file)
