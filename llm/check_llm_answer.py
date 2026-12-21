def check_llm_answer_consistency(case, llm_answer):
    result = {
        "status": "",
        "reason": "",
        "needs_manual_review": False
    }

    llm_answer = llm_answer.lower().strip()
    no_answer_in_db = llm_answer == "в базе нет ответа."

    if case["answerable"] == True and no_answer_in_db:
        result["status"] = "failed"
        result["reason"] = "Unreasonable refusal"
        result["needs_manual_review"] = True
    elif case["answerable"] == False and no_answer_in_db:
        result["status"] = "passed"
        result["reason"] = "Expected behavior"
        result["needs_manual_review"] = False
    elif case["answerable"] == True and not no_answer_in_db:
        result["status"] = "needs_review"
        result["reason"] = "Need to check content"
        result["needs_manual_review"] = True
    elif case["answerable"] == False and not no_answer_in_db:
        result["status"] = "needs_review"
        result["reason"] = "Need to check on false content"
        result["needs_manual_review"] = True

    return result


class ReviewCancelled(Exception):
    """Проверяющий завершил опрос командой exit."""


def ask_yes_no(question):
    while True:
        user_input = input(f"{question} (yes/no/exit): ").strip().lower()

        if user_input == "exit":
            raise ReviewCancelled()

        if user_input == "yes":
            return True
        if user_input == "no":
            return False

        print("Введите yes, no или exit.")


def add_final_status_for_llm_answer(not_full, unsupported_claims):
        if type(not_full) is not bool or type(unsupported_claims) is not bool:
            raise ValueError("Unexpected value type")

        if not_full or unsupported_claims:
            return "failed"
        else:
            return "passed"
