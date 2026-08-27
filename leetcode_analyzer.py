
"""
leetcode_analyzer.py
---------------------
LeetCode has no official public REST API, but its public GraphQL
endpoint (used by leetcode.com itself) can be queried for a user's
public stats without authentication. This is the same approach used
by many open-source "leetcode stats card" projects.
 
NOTE: If LeetCode changes their GraphQL schema, this may need updating.
"""
 
import requests
 
LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"
 
# Primary query: matches the data source used by LeetCode's newer "/u/username"
# profile pages. More reliable for accounts on the new profile system.
QUERY_V2 = """
query userProfileUserQuestionProgressV2($userSlug: String!) {
  userProfileUserQuestionProgressV2(userSlug: $userSlug) {
    numAcceptedQuestions {
      difficulty
      count
    }
  }
}
"""
 
# Fallback query: older but widely-used endpoint, kept in case V2 is
# unavailable for a given account or region.
QUERY_LEGACY = """
query userProblemsSolved($username: String!) {
  matchedUser(username: $username) {
    username
    submitStats {
      acSubmissionNum {
        difficulty
        count
      }
    }
  }
}
"""
 
 
def extract_username(url_or_username: str) -> str:
    url_or_username = url_or_username.strip().rstrip("/")
    if "leetcode.com" in url_or_username:
        after_domain = url_or_username.split("leetcode.com/")[-1]
        parts = [p for p in after_domain.split("/") if p]
        # Newer profile URLs look like leetcode.com/u/username/
        if parts and parts[0] == "u" and len(parts) > 1:
            return parts[1]
        return parts[0] if parts else url_or_username
    return url_or_username
 
 
def _query_leetcode(query: str, variables: dict) -> dict:
    resp = requests.post(
        LEETCODE_GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Content-Type": "application/json", "Referer": "https://leetcode.com"},
        timeout=10,
    )
    try:
        return resp.json()
    except ValueError:
        # LeetCode returned non-JSON (e.g. a Cloudflare block page or HTML
        # error page) -- surface the raw response so it's debuggable instead
        # of a bare "Expecting value" error.
        raise RuntimeError(
            f"LeetCode returned an unexpected (non-JSON) response, status "
            f"{resp.status_code}. First 200 chars: {resp.text[:200]!r}"
        )
 
 
def analyze_leetcode(url_or_username: str) -> dict:
    username = extract_username(url_or_username)
    result = {
        "username": username,
        "valid": False,
        "total_solved": 0,
        "easy": 0,
        "medium": 0,
        "hard": 0,
        "score": 0.0,
        "error": None,
    }
 
    try:
        # Try the newer V2 endpoint first (matches new "/u/" profile pages).
        data = _query_leetcode(QUERY_V2, {"userSlug": username})
        progress = data.get("data", {}).get("userProfileUserQuestionProgressV2")
 
        counts = {"easy": 0, "medium": 0, "hard": 0}
        found = False
        if progress and progress.get("numAcceptedQuestions"):
            for entry in progress["numAcceptedQuestions"]:
                diff = entry["difficulty"].lower()
                if diff in counts:
                    counts[diff] = entry["count"]
                    found = True
 
        if not found:
            # Fall back to the legacy query if V2 returned nothing usable.
            data = _query_leetcode(QUERY_LEGACY, {"username": username})
            matched_user = data.get("data", {}).get("matchedUser")
            if not matched_user:
                result["error"] = "LeetCode user not found or profile is private."
                return result
            for entry in matched_user["submitStats"]["acSubmissionNum"]:
                diff = entry["difficulty"].lower()
                if diff in counts:
                    counts[diff] = entry["count"]
                    found = True
 
        if not found:
            result["error"] = "LeetCode user not found or profile is private."
            return result
 
        result["valid"] = True
        result["easy"] = counts["easy"]
        result["medium"] = counts["medium"]
        result["hard"] = counts["hard"]
        result["total_solved"] = counts["easy"] + counts["medium"] + counts["hard"]
 
        # --- scoring heuristic (0-10 scale) ---
        # Weight harder problems more, benchmarked against 300 total
        # weighted problems solved as "full score" (10/10).
        weighted = counts["easy"] * 1 + counts["medium"] * 2 + counts["hard"] * 3
        result["score"] = round(min(weighted / 300, 1.0) * 10, 2)
 
    except requests.RequestException as e:
        result["error"] = f"Network error while contacting LeetCode: {e}"
    except RuntimeError as e:
        result["error"] = str(e)
    except (KeyError, ValueError) as e:
        result["error"] = f"Unexpected response format from LeetCode: {e}"
 
    return result