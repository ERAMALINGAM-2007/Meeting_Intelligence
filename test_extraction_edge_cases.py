from services.extraction import MeetingExtractionService


service = MeetingExtractionService()


test_cases = {

    "missing_owner": """
The team discussed the mobile application.

The login screen needs to be redesigned.
Someone should update the documentation.

No person was assigned to these tasks.
""",

    "discussion_without_decision": """
The team discussed whether to use PostgreSQL or MongoDB.

Rahul prefers PostgreSQL.

Priya prefers MongoDB.

The team agreed to discuss the database choice again next week.
""",

    "clear_decision": """
The team discussed the database options.

After discussion, everyone agreed to use PostgreSQL
for the project.
""",

    "no_action_items": """
The team reviewed the project's current progress.

The authentication module is 80 percent complete.

The team discussed the testing strategy.
No tasks were assigned.
""",

    "multiple_actions": """
Priya will finish the login API by Friday.

Rahul will prepare the test cases by Monday.

Arun will deploy the application after testing is complete.
""",

    "ambiguous_commitment": """
Someone should probably improve the documentation.

It would be good if we could improve the API performance.

The team may consider adding caching later.
"""
}


for name, transcript in test_cases.items():

    print("\n" + "=" * 70)
    print(f"TEST CASE: {name}")
    print("=" * 70)

    try:

        result = service.analyze(transcript)

        print(result.model_dump_json(indent=2))

    except Exception as error:

        print("ERROR:")
        print(error)