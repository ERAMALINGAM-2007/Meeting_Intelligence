from services.extraction import MeetingExtractionService


transcript = """
Rahul: The authentication API is still incomplete.

Priya: I can finish the authentication API by Friday.

Arun: Once Priya completes it, I will test the API.

Rahul: We also need to decide which database to use.

Priya: I recommend PostgreSQL.

Arun: I agree. PostgreSQL will work better for our transactions.

Rahul: Okay, let's use PostgreSQL.

Priya: I'll also update the API documentation after completing the API.
"""


service = MeetingExtractionService()

result = service.analyze(transcript)

print("\nMEETING ANALYSIS\n")
print(result.model_dump_json(indent=2))