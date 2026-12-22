from datetime import datetime

def get_datetime() -> str:
    """This tool returns time for each call.
    
    Return:
        year-month-dayThour-minute-seconds
    """
    sid = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
    return sid

