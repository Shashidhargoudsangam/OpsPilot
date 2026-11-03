
from app.log_tools import search_logs


# Test an empty keyword
try:
    search_logs("")
except ValueError as error:
    print("Empty keyword rejected successfully!")
    print(error)


# Test a keyword with only spaces
try:
    search_logs("   ")
except ValueError as error:
    print("\nBlank keyword rejected successfully!")
    print(error)


# Test a keyword with no matches
results = search_logs("NONEXISTENT_ERROR")
print("\nNo-match test passed:", len(results) == 0)
print("Matches found:", len(results))
