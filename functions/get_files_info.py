import pathlib
from functools import wraps
import subprocess

WORKING_DIRECTORY = "calculator"
working_path = pathlib.Path(WORKING_DIRECTORY).resolve()


def handle_errors(prefix=""):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                return f"Error: {prefix}{e}"

        return wrapper

    return decorator


@handle_errors()
def get_files_info(directory="."):
    analyzed_path = working_path.joinpath(directory).resolve()
    if not analyzed_path.is_relative_to(working_path) or not analyzed_path.exists():
        return f'Error: Cannot list "{analyzed_path}" as it is outside the permitted working directory'
    if not analyzed_path.is_dir():
        return f'Error: "{analyzed_path}" is not a directory'
    contents = []
    for item in analyzed_path.iterdir():
        contents.append(
            f"- {item.name}: file_size={item.stat().st_size} bytes, is_dir={item.is_dir()}"
        )
    return "\n".join(contents)


@handle_errors()
def get_file_content(file_path):
    analyzed_file = working_path.joinpath(file_path).resolve()
    if not analyzed_file.is_relative_to(working_path):
        return f'Error: Cannot list "{analyzed_file}" as it is outside the permitted working directory'
    if analyzed_file.is_dir() or not analyzed_file.exists():
        return f'Error: File not found or is not a regular file: "{analyzed_file}"'
    MAX_CHARS = 10000
    with open(analyzed_file, "r") as f:
        file_content_string = f.read(MAX_CHARS)
        if len(file_content_string) == MAX_CHARS:
            file_content_string += (
                f'\n...File "{analyzed_file}" truncated at {MAX_CHARS} characters'
            )
    return file_content_string


@handle_errors()
def write_file(file_path, content):
    analyzed_file = working_path.joinpath(file_path).resolve()
    if not analyzed_file.is_relative_to(working_path):
        return f'Error: Cannot write to "{analyzed_file}" as it is outside the permitted working directory'
    analyzed_file.parent.mkdir(parents=True, exist_ok=True)
    with open(analyzed_file, "w") as f:
        f.write(content)
    return (
        f'Successfully wrote to "{analyzed_file}" ({len(content)} characters written)'
    )


@handle_errors(prefix="executing Python file: ")
def run_python_file(file_path, args=[]):
    analyzed_file = working_path.joinpath(file_path).resolve()
    if not analyzed_file.is_relative_to(working_path):
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    if analyzed_file.is_dir() or not analyzed_file.exists():
        return f'Error: File "{file_path}" not found.'
    if analyzed_file.suffix != ".py":
        return f'Error: "{file_path}" is not a Python file.'
    command = ["python3", analyzed_file]
    command.extend(args)
    proc = subprocess.run(command, capture_output=True, timeout=30.0, cwd=working_path)
    stdout = proc.stdout.decode("utf-8")
    stderr = proc.stderr.decode("utf-8")
    output = []
    if stdout:
        output.append(f"STDOUT: {stdout}")
    if stderr:
        output.append(f"STDERR: {stderr}")
    if len(output) == 0:
        return "No output produced."
    output_str = "\n".join(output)
    if proc.returncode != 0:
        output_str += f"\nProcess exited with code {proc.returncode}"
    return output_str
