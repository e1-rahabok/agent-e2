"""Chat messages: one user message with its images, and the size estimate of a prompt.

Inputs: text, images (the content parts of a screenshot) and the chat messages of a conversation. Outputs: a message dict
for the model client (user_message); an estimate of a prompt's tokens at 4 characters a token and each image at cfg
image_tokens (tokens, msgs_tokens); whether the prompt and the answer budget fit the deployed context window (over_window).
"""
import json


def user_message(text, images):
    if not images:
        return {'role': 'user', 'content': text}
    return {'role': 'user', 'content': [{'type': 'text', 'text': text}] + images}


def tokens(text):
    return len(text) // 4


def msgs_tokens(msgs, cfg):
    """Estimated prompt size of a conversation: text at 4 characters per token, each image at cfg image_tokens."""
    n = 0
    for m in msgs:
        c = m.get('content')
        if isinstance(c, str):
            n += tokens(c)
        elif isinstance(c, list):
            for part in c:
                n += tokens(part.get('text', '')) if part.get('type') == 'text' else cfg.get('image_tokens', 1500)
        for tc in m.get('tool_calls') or []:
            n += tokens(json.dumps(tc))
    return n


def over_window(msgs, cfg):
    """True when the prompt plus the answer budget would not fit the deployed context window (cfg context_window)."""
    window = cfg.get('context_window')
    return bool(window) and msgs_tokens(msgs, cfg) + cfg['max_tokens'] > window
