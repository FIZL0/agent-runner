"""B937: answering a question card never scrolls the chat to its end (the reader keeps their place)."""
import pathlib, re

PAGE = pathlib.Path(__file__).resolve().parent.parent / 'agent_runner' / 'page'


def body(src, name):
    i = src.index(f'function {name}(')
    j = src.find('\nfunction ', i + 1)
    j2 = src.find('\nasync function ', i + 1)
    ends = [x for x in (j, j2) if x > 0]
    return src[i:min(ends) if ends else len(src)]


def test_answer_keeps_place():
    src = (PAGE / '095-question.js').read_text()
    for name in ('questionSend', 'questionQueue'):
        b = body(src, name)
        for bad in ('feedRest(', 'pastDown(', 'toEnd(', 'S.pin=true'):
            assert bad not in b, f'{name} moves the chat: {bad}'


if __name__ == '__main__':
    test_answer_keeps_place()
    print('ok')
