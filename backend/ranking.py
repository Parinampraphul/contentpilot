import re
from datetime import datetime, timezone

WEIGHTS = {
    "Topic relevance": 30,
    "Professional fit": 25,
    "Recency": 15,
    "Source quality": 10,
    "Novelty": 10,
    "Discussion": 10,
}


def rank(story, interests, history):
    title = story["title"].lower()
    text = title + " " + story["evidence"].lower()
    matches = [
        key
        for key in interests
        if re.search(r"(?<!\w)" + re.escape(key.lower()) + r"(?!\w)", text)
    ]
    matches.sort(key=interests.get, reverse=True)
    topic = matches[0] if matches else ""
    relevance = 0
    if matches:
        relevance = 100 if any(k.lower() in title for k in matches) else 65
    fit = 20 * interests.get(topic, 0)
    recency = 30
    if story["published_at"]:
        days = (datetime.now(timezone.utc) - story["published_at"]).days
        recency = max(0, 100 - 5 * max(0, days))
    repeat = history.get(topic, 0)
    novelty = max(0, 100 - repeat * 25) if topic else 50
    cues = ["?", "trade-off", "lesson", "how ", "why ", "challenge", " vs ", "impact"]
    discussion = min(100, 25 * sum(cue in text for cue in cues))
    values = [
        relevance,
        fit,
        recency,
        20 * story["priority_level"],
        novelty,
        discussion,
    ]
    points = {
        k: round(weight * value / 100, 2)
        for (k, weight), value in zip(WEIGHTS.items(), values)
    }
    reason = (
        f"Matches {topic} at priority {interests[topic]}/5"
        if topic
        else f"From a source you rated {story['priority_level']}/5"
    )
    return dict(
        **story,
        topic=topic,
        points=points,
        score=round(sum(points.values()), 2),
        reason=reason,
    )
