import json, sys, time
d = json.load(open(sys.argv[1]))
d['chat_needs'] = [{'chat': 'c1', 'id': 'q1', 'title': 'Planning chat', 'at': time.time() - 120,
                    'question': 'Which layout should the release page use? See the concept (K53).',
                    'options': [{'name': 'Cards', 'rec': True}, {'name': 'Table'}]}]
d['needs'] = []
json.dump(d, open(sys.argv[2], 'w'))
