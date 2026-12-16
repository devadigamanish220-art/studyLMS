import json
from urllib import request as http_request

from django.conf import settings


def _local_answer(action, question, context):
    if action == 'plan':
        return (f"Here is a practical plan for {context['subjects'] or 'your current subjects'}:\n\n"
                "1. Choose one priority topic and study it for 25 minutes.\n"
                "2. Take a 5-minute break, then solve 2 practice questions.\n"
                "3. Record a study session and mark the related task complete.\n"
                "4. Review your progress at the end of the day and adjust tomorrow's block.")
    if action == 'improve':
        if context['total_minutes'] == 0:
            return "Start with one focused 25-minute session today. Add a small task to your planner, remove distractions, and record the session so StudyFlow can measure your rhythm."
        return (f"You have completed {context['completed_tasks']} of {context['total_tasks']} tasks and focused for {context['total_minutes']} minutes. "
                "To improve, schedule your hardest task first, use shorter focused blocks, and review unfinished tasks before creating new ones.")
    return (f"StudyFlow Assistant: {question}\n\n"
            "Break the question into a definition, a small example, and one practice exercise. "
            "Write down what you already know, attempt the exercise without notes, then review the mistake and explain the idea in your own words.")


def generate_answer(action, question, context):
    if not settings.AI_API_KEY:
        return _local_answer(action, question, context)
    prompt = {
        'ask': f"Answer this student's study question clearly and briefly: {question}",
        'plan': 'Create a realistic 7-day study plan using the student context. Include daily focus blocks and review time.',
        'improve': 'Give three specific improvement suggestions based on the student context. Avoid generic advice.',
    }[action]
    payload = json.dumps({'model': settings.AI_MODEL, 'messages': [
        {'role': 'system', 'content': 'You are StudyFlow Assistant, a supportive academic coach. Do not invent grades or claim to access private data.'},
        {'role': 'user', 'content': f'{prompt}\nStudent context: {context}'},
    ], 'temperature': 0.4}).encode()
    req = http_request.Request(f'{settings.AI_BASE_URL.rstrip("/")}/chat/completions', data=payload, headers={'Authorization': f'Bearer {settings.AI_API_KEY}', 'Content-Type': 'application/json'})
    try:
        with http_request.urlopen(req, timeout=15) as response:
            data = json.loads(response.read().decode())
        return data['choices'][0]['message']['content'].strip()
    except Exception:
        return _local_answer(action, question, context)
