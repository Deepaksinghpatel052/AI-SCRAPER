def extract_text(message) -> str:
    """
    Return the concatenated text from a Claude response, skipping any
    thinking blocks.

    Current-gen models (e.g. claude-sonnet-5) run adaptive thinking by
    default, so message.content[0] is often a ThinkingBlock rather than the
    actual answer — assuming index 0 is text breaks with
    "'ThinkingBlock' object has no attribute 'text'". Always extract by
    block type instead.
    """
    return "".join(
        block.text for block in message.content if block.type == "text"
    ).strip()
