"""Ask every question, check the expected words appear, report accuracy and speed."""
import json
import sys
import time
import httpx

questions = json.load(open("eval/questions.json"))
passed, seconds = 0, []
for item in questions:
    for attempt in range(4):
        r = httpx.post("http://localhost:8000/ask", json={"question": item["q"]}, timeout=120)
        if r.status_code != 502:
            break
        print("  agent unavailable, retrying...")
        time.sleep(20 * (attempt + 1))
    
    if r.status_code != 200:
        print("ERROR", item["q"], r.text[:200])
    else:
        data = r.json()
        ok = all(word.lower() in data["answer"].lower() for word in item["expect"])
        passed += ok
        seconds.append(data["seconds"])
        print("PASS" if ok else "FAIL", f"{data['seconds']}s", item["q"])
    time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 6)  # free-tier rate limit

print(f"\nAccuracy: {passed}/{len(questions)}")
if seconds:
    print(f"Average seconds: {sum(seconds) / len(seconds):.2f}")
