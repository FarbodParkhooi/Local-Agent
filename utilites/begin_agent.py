from pathlib import Path

BASE_DIR              = Path(__file__).resolve().parent.parent
CLASSIFIER_SOUL       = (BASE_DIR / "agent" / "classifier" / "classifier.soul")
TRANSLATOR_SOUL       = (BASE_DIR / "agent" / "translator" / "translator.soul")
AGENT_SOUL            = (BASE_DIR / "agent" / "system.soul")
CHAT_HISTORY          = (BASE_DIR / "agent" / "agent_history.hist")
CLASSIFIER_HISTORY    = (BASE_DIR / "agent" / "classifier" / "classifier_history.hist")
TRANSLATOR_HISTORY    = (BASE_DIR / "agent" / "translator" / "translator_history.hist")

def validate_history_files() -> tuple[bool, str]:
    """
        Checks if all history files are available. if not, resets them

        returns a tuple (validated:bool, description:str)
    """
    validated = CLASSIFIER_HISTORY.is_file() and TRANSLATOR_HISTORY.is_file() and CHAT_HISTORY.is_file()
    if validated:   return (True, "Every file existed.")
    else:
        # First deleting all of history files if some of them are still not deleted
        CLASSIFIER_HISTORY.unlink(True)
        TRANSLATOR_HISTORY.unlink(True)
        CHAT_HISTORY.unlink(True)
        # Create blank history files
        CLASSIFIER_HISTORY.write_text("")
        TRANSLATOR_HISTORY.write_text("")
        CHAT_HISTORY.write_text("")
        
        return (True, "Restarted history. Some files were missing")

def validate_soul_files() -> tuple[bool, str]:
    """
        Checks if all soul files are available. if not, quits

        returns a tuple (validated:bool, description:str)
    """
    validated = CLASSIFIER_SOUL.is_file() and TRANSLATOR_SOUL.is_file() and AGENT_SOUL.is_file()
    if validated:   return (True,  "Every file existed.")
    else:           return (False, "Some souls were missing. You can't run agent without them")

