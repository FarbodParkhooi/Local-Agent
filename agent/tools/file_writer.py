from pathlib import Path

def write_file(file_address:str|Path, data:str) -> str:
    """Using this tool you can write on files.

    If file doesn't exists, it would create the file
    And if file exists, it will overwrite it. 
    BE CAREFUL: if file exists and this tool be used, the file data will be replaced completely by new data.

    Args:
        file_address: Path to the file. DO NOT insert directory path, just real file addresses.
        data: the data you would like to write in the file
    """
    try:
        file = Path(file_address)

        file.write_text(data, encoding="utf-8")

        return "File saved successfully."

    except Exception as exc:
        return f"FILE_WRITER_FAILED: {exc}"
