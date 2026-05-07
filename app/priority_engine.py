from app.email_logic import build_email_text


PRIORITY_SCORE = {
    "spam": 0,
    "baja": 1,
    "media": 2,
    "alta": 3,
}


def highest_priority(current_priority: str, new_priority: str):
    current_score = PRIORITY_SCORE.get(current_priority, 2)
    new_score = PRIORITY_SCORE.get(new_priority, 2)

    if new_score > current_score:
        return new_priority

    return current_priority


def lowest_priority(current_priority: str, new_priority: str):
    current_score = PRIORITY_SCORE.get(current_priority, 2)
    new_score = PRIORITY_SCORE.get(new_priority, 2)

    if new_score < current_score:
        return new_priority

    return current_priority


def contains_any(text: str, words: list[str]):
    text = text.lower()

    for word in words:
        word = str(word).lower().strip()

        if not word:
            continue

        if word in text:
            return True

    return False


def sender_matches(sender: str, patterns: list[str]):
    sender = sender.lower()

    for pattern in patterns:
        pattern = str(pattern).lower().strip()

        if not pattern:
            continue

        if pattern in sender:
            return True

    return False


def apply_user_priority_rules(email: dict, model_priority: str, settings: dict):
    """
    Mezcla:
    - prioridad del modelo
    - reglas configuradas por el usuario
    - remitentes VIP
    - palabras clave
    - contexto detectado
    - correcciones manuales previas
    """

    priority = model_priority or "media"

    if email.get("user_label"):
        return email["user_label"]

    text = build_email_text(email).lower()
    sender = email.get("from", "").lower()

    contexts = email.get("context", [])

    if isinstance(contexts, str):
        contexts = [item.strip() for item in contexts.split(",") if item.strip()]

    vip_senders = settings.get("vip_senders", [])
    high_keywords = settings.get("high_keywords", [])
    medium_keywords = settings.get("medium_keywords", [])
    low_keywords = settings.get("low_keywords", [])
    spam_keywords = settings.get("spam_keywords", [])
    priority_contexts = settings.get("priority_contexts", {})

    # 1. Remitentes VIP siempre alta
    if sender_matches(sender, vip_senders):
        return "alta"

    # 2. Spam tiene prioridad absoluta hacia abajo
    if contains_any(text, spam_keywords):
        return "spam"

    # 3. Palabras urgentes
    if contains_any(text, high_keywords):
        priority = "alta"

    # 4. Palabras medias
    elif contains_any(text, medium_keywords):
        priority = highest_priority(priority, "media")

    # 5. Palabras bajas
    elif contains_any(text, low_keywords):
        priority = lowest_priority(priority, "baja")

    # 6. Reglas por contexto
    for context in contexts:
        context_priority = priority_contexts.get(context)

        if not context_priority:
            continue

        if context_priority == "spam":
            priority = "spam"
        elif context_priority == "alta":
            priority = highest_priority(priority, "alta")
        elif context_priority == "media":
            priority = highest_priority(priority, "media")
        elif context_priority == "baja":
            priority = lowest_priority(priority, "baja")

    return priority