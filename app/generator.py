"""Small autoregressive query and language model. NumPy inference, no external calls."""
from functools import lru_cache
from pathlib import Path
import re
import numpy as np


def features(text):
    words = re.findall(r'[a-z]+', text.lower())
    return words + ['_'.join(pair) for pair in zip(words, words[1:])]


@lru_cache(maxsize=1)
def weights():
    with np.load(Path(__file__).with_name('boost_gru.npz'), allow_pickle=False) as archive:
        w = {k: archive[k] for k in archive.files}
    w['vocab'] = {word: i for i, word in enumerate(w['vocab'].tolist())}
    w['tokens'] = w['tokens'].tolist()
    return w


def generate(text, steps=48):
    """Encode question features, then generate one token conditioned on previous tokens."""
    w = weights()
    ids = [w['vocab'][x] for x in features(text) if x in w['vocab']]
    if not ids:
        return [], 0.
    context = np.tanh(w['encoder.weight'][ids].sum(axis=0) + w['bias'])
    h, token, score, words = context.copy(), 1, 1., []
    for _ in range(steps):
        inputs = np.concatenate((w['embed.weight'][token], context))
        x = w['gru.weight_ih_l0'] @ inputs + w['gru.bias_ih_l0']
        y = w['gru.weight_hh_l0'] @ h + w['gru.bias_hh_l0']
        xr, xz, xn = np.split(x, 3)
        yr, yz, yn = np.split(y, 3)
        reset = 1 / (1 + np.exp(-xr-yr))
        update = 1 / (1 + np.exp(-xz-yz))
        h = update*h + (1-update)*np.tanh(xn + reset*yn)
        logits = w['out.weight'] @ h + w['out.bias']
        token = int(logits.argmax())
        score = min(score, float(1 / np.exp(logits-logits[token]).sum()))
        if token == 2:
            return words, score
        words.append(w['tokens'][token])
    return [], 0.


GROUPS = {'city','cuisine','week','month','day','restaurant','platform','version','payment_method'}


def propose(question, metrics):
    words, score = generate('plan '+question, 10)
    text = ' '.join(words)
    pattern = r'measure ([a-z_]+)(?: by ([a-z_]+))?(?: sort (asc|desc))?'
    match = re.fullmatch(pattern, text)
    if not match or score < .72:
        return None
    key, group, sort = match.groups()
    if key not in metrics or (group and group not in GROUPS) or (sort and not group):
        return None
    return {'metric':key, 'group':group and group.replace('_',' '), 'sort':sort, 'text':text}


def describe(key, rows, group, unit, fmt):
    """Generate a short reading of verified results. Bind all factual slots after decoding."""
    valid = [row for row in rows if row.get('value') is not None]
    if not valid:
        return ''
    values = {}
    if group and len(valid)>1:
        if group in ('day','week','month'):
            timeline = sorted(valid,key=lambda r:r['label'])
            start,end = timeline[0],timeline[-1]
            if start['value']==end['value']:
                return ''
            shape = 'rise' if end['value']>start['value'] else 'fall'
            values = {'<first>':fmt(start['value'],unit), '<last>':fmt(end['value'],unit),
                      '<begin>':str(start['label']), '<end>':str(end['label'])}
        else:
            low, high = min(valid,key=lambda r:r['value']),max(valid,key=lambda r:r['value'])
            if low['value']==high['value']:
                return ''
            shape = 'range'
            values = {'<low>':fmt(low['value'],unit), '<high>':fmt(high['value'],unit),
                      '<small>':str(low['label']), '<large>':str(high['label'])}
    else:
        shape = 'single'
        values = {'<value>':fmt(valid[0]['value'],unit)}
    topic = {
        'roas':'credit','revenue':'credit','attributed_orders':'credit',
        'gmv':'sales','orders':'sales','aov':'basket','conversion':'clicks','ctr':'reach',
        'failure_rate':'payment','failed':'payment','spend':'cost','cpc':'cost',
        'cancelled':'cancel','cancel_rate':'cancel','sessions':'traffic','session_cvr':'traffic'
    }.get(key,'general')
    words, score = generate(f'brief {shape} {topic}')
    if not words or score<.25 or sorted(re.findall(r'<[^>]+>',' '.join(words)))!=sorted(values):
        return ''
    if shape=='rise' and 'rose' not in words or shape=='fall' and 'fell' not in words:
        return ''
    if shape=='range' and words.index('<small>')>words.index('<large>'):
        return ''
    if shape in ('rise','fall') and words.index('<begin>')>words.index('<end>'):
        return ''
    for slot in ('<small>','<large>','<begin>','<end>'):
        if group=='week' and slot in values:
            values[slot]='week '+values[slot]
    sentence=' '.join(values.get(token,token) for token in words).replace(' .','.').replace(' ,',',')
    return sentence
