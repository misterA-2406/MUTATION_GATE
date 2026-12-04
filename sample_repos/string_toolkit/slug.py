import re

def to_slug(text):
    cleaned = re.sub(r'[^\w\s-]', '', text.lower().strip())
    return re.sub(r'[\s_-]+', '-', cleaned)

def truncate_words(text, limit):
    words = text.split()
    return ' '.join(words[:limit])
