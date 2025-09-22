import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from rich import print as rprint
from functions.get_files_info import (
    get_files_info,
    get_file_content,
    write_file,
    run_python_file,
)

funcs = {
    get_files_info.__name__: get_files_info,
    get_file_content.__name__: get_file_content,
    write_file.__name__: write_file,
    run_python_file.__name__: run_python_file,
}


def is_verbose() -> bool:
    if len(sys.argv) > 2:
        if sys.argv[2] == "--verbose":
            return True
    return False


def call_function(function_call_part: types.FunctionCall, verbose=False):
    func_name = function_call_part.name
    if func_name is None:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name="",
                    response={"error": "Function name is missing"},
                )
            ],
        )
    if verbose:
        print(f"Calling function: {func_name}({function_call_part.args})")
    else:
        print(f" - Calling function: {func_name}")
    args = function_call_part.args
    func_args = args if args is not None else {}
    if func_name not in funcs:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=func_name,
                    response={"error": f"Unknown function: {func_name}"},
                )
            ],
        )
    function_result = funcs[func_name](**func_args)
    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=func_name,
                response={"result": function_result},
            )
        ],
    )


def main():
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    if len(sys.argv) <= 1:
        print("Prompt is missing in the input")
        sys.exit(1)
    user_prompt = sys.argv[1]
    messages = [types.Content(role="user", parts=[types.Part(text=user_prompt)])]
    system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""
    schema_get_files_info = types.FunctionDeclaration(
        name="get_files_info",
        description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "directory": types.Schema(
                    type=types.Type.STRING,
                    description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
                )
            },
        ),
    )
    schema_get_file_content = types.FunctionDeclaration(
        name="get_file_content",
        description="Reads a specified file and returns its content.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "file_path": types.Schema(
                    type=types.Type.STRING,
                    description="The path to the file to read. Required.",
                )
            },
        ),
    )
    schema_run_python_file = types.FunctionDeclaration(
        name="run_python_file",
        description="Runs a specified python file and returns the result of the execution.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "file_path": types.Schema(
                    type=types.Type.STRING,
                    description="The path to the python file to execute. Required",
                ),
                "args": types.Schema(
                    type=types.Type.ARRAY,
                    description="A list of arguments to pass to the executed python file. Optional.",
                    items=types.Schema(
                        type=types.Type.STRING,
                        description="An argument to pass to the executed python file.",
                    ),
                ),
            },
        ),
    )
    schema_write_file = types.FunctionDeclaration(
        name="write_file",
        description="Writes to a specified file.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "file_path": types.Schema(
                    type=types.Type.STRING,
                    description="The path to the file to write to. Required",
                ),
                "content": types.Schema(
                    type=types.Type.STRING,
                    description="A string to write to the specified file. Required",
                ),
            },
        ),
    )
    available_functions = types.Tool(
        function_declarations=[
            schema_get_files_info,
            schema_get_file_content,
            schema_run_python_file,
            schema_write_file,
        ]
    )
    for _ in range(20):
        rprint(messages)
        response = client.models.generate_content(
            model="gemini-2.0-flash-001",
            contents=messages,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt, tools=[available_functions]
            ),
        )
        func_calls = response.function_calls
        if func_calls:
            for func_call in func_calls:
                function_call_result = call_function(func_call)
                messages.append(function_call_result)
                if is_verbose():
                    parts = function_call_result.parts
                    if parts is None:
                        raise Exception("Parts are none.")
                    func_resp = parts[0].function_response
                    if func_resp is None:
                        raise Exception("Function response is None")
                    print(f"-> {func_resp.response}")
        else:
            resp_txt = response.text
            if resp_txt is not None:
                print(resp_txt)
                break
        if is_verbose():
            print(f"User prompt: {user_prompt}")
            usage_metadata = response.usage_metadata
            prompt_token_count = (
                usage_metadata.prompt_token_count if usage_metadata is not None else ""
            )
            candidates_token_count = (
                usage_metadata.candidates_token_count
                if usage_metadata is not None
                else ""
            )
            print(f"Prompt tokens: {prompt_token_count}")
            print(f"Response tokens: {candidates_token_count}")
        candidates = response.candidates
        if candidates is not None:
            if len(candidates) > 0:
                for candidate in candidates:
                    content = candidate.content
                    if content is not None:
                        messages.append(
                            types.Content(role=content.role, parts=content.parts)
                        )


if __name__ == "__main__":
    main()
