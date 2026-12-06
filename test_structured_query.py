
from retrieval.structured_query import get_expense_total

questions = [
    "What is the total IT expenditure?",
    "What is the total Finance expenditure?",
    "What is the overall company expenditure?",
    "Who manages the IT department?"
]

for question in questions:

    print("\nQuestion:", question)

    result = get_expense_total(question)

    if result:
        print("Answer:", result["answer"])
        print("Records used:", result["records_used"])
        print("Sources:", result["sources"])
    else:
        print("Not an expense-total question.")
