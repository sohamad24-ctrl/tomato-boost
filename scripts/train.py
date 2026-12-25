"""Train a domain-specific generative model using synthetic utterances and the public YAML.
CPU only. No production records, evaluation cases or customer data are used for training.
"""
import random
from pathlib import Path

import numpy as np
import torch
from torch import nn
import yaml
from app.generator import features

torch.manual_seed(174)
torch.set_num_threads(3)
rng=random.Random(174)
choice=rng.choice
spec=yaml.safe_load(Path('app/metrics.yml').read_text(encoding='utf8'))['metrics']
groups={'city':['city','market','cities','locations'],'week':['week','weeks'],
        'month':['month','months'],'day':['day','days'],'cuisine':['cuisine','cuisines','food category'],
        'restaurant':['restaurant','restaurants','store','outlet','partner'],
        'platform':['platform','device'],'version':['app version','build'],
        'payment_method':['payment method','payment mode']}
extra={'gmv':['merchandise sales','value of food sold','food sales','sales volume','rupees in sales'],
       'clicks':['number of ad taps','how often people clicked','paid clicks'],
       'spend':['money spent on ads','advertising outlay','boost expenses','ad costs','marketing expenses'],
       'orders':['completed deliveries','food orders','number of deliveries','order volume'],
       'conversion':['share of clicks resulting in deliveries','click conversion','clicks that became orders'],
       'roas':['payback on ad spend','return for each rupee spent','sales per rupee of ads'],
       'failure_rate':['percentage of unsuccessful payments','rate of payment failures','failed payment share'],
       'cpc':['average price for one click','cost of each click'],
       'aov':['typical basket size','mean basket size','average order amount'],
       'ctr':['ad clickthrough','how often impressions turned into clicks'],
       'sessions':['app visits','visits to the app']}
questions=[]
for key,meta in spec.items():
    for i in range(850):
        metric=choice(meta['terms']+extra.get(key,[]))
        prefix=choice(['show','what was','how many','find','give me','report','tell me','calculate','total','overall',''])
        scope=choice(['','','','in Bangalore','for Pune','in June','during week 21','in Chennai','in July',
                      'in Delhi in August','for Android','in week 12','on iOS','in India','for Pizza'])
        group=choice(list(groups)+[None]*6)
        target='measure '+key
        q=f'{prefix} {metric} {scope}'
        if group:
            target+=' by '+group
            noun=choice(groups[group])
            if rng.random()<.47:
                sort=choice(['asc','desc'])
                adjective=choice(['highest','most','biggest','largest','best','top'] if sort=='desc'
                                 else ['lowest','smallest','least','worst','bottom'])
                q=choice([f'which {noun} had the {adjective} {metric} {scope}',
                          f'{adjective} {noun} by {metric} {scope}',
                          f'{noun} with {adjective} {metric} {scope}',
                          f'{prefix} the {adjective} {metric} by {noun} {scope}'])
                target+=' sort '+sort
            else:
                group_word=choice(['by','for each','across','per','split by','broken down by','grouped by'])
                q=choice([f'{prefix} {metric} {scope} {group_word} {noun}',
                          f'{prefix} {metric} {group_word} {noun} {scope}',
                          f'{noun} wise {metric} {scope}'])
                if group in ('week','day','month') and rng.random()<.4:
                    q={'week':'weekly','month':'monthly','day':'daily'}[group]+' '+metric+' '+scope
        questions.append(('plan '+q,target))

# Delexicalised data-to-text examples. Values are deliberately outside the vocabulary.
shapes={
    'single':['The selected result is <value> .','This selection returns <value> .'],
    'range':['Across the displayed groups , results range from <low> for <small> to <high> for <large> .',
             'Among these results , <small> is lowest at <low> and <large> is highest at <high> .'],
    'rise':['This measure rose from <first> in <begin> to <last> in <end> .',
            'Between <begin> and <end> , the result rose from <first> to <last> .'],
    'fall':['This measure fell from <first> in <begin> to <last> in <end> .',
            'Between <begin> and <end> , the result fell from <first> to <last> .']}
advice={
    'credit':'Use the rollout study to check how much demand advertising created .',
    'sales':'Compare order counts with basket size to separate demand from mix .',
    'basket':'Check the mix of cuisines before attributing differences to pricing .',
    'clicks':'Compare this with cost per click before adjusting bids .',
    'reach':'Check whether those clicks also led to delivered orders .',
    'payment':'Split attempts by app version and payment method to isolate failures .',
    'cost':'Compare attributed sales and incremental return before moving spend .',
    'cancel':'Inspect cancellation shares using all attempts as the denominator .',
    'traffic':'Compare visits with completed orders to check the checkout funnel .',
    'general':'Check the breakdown by city before making a national recommendation .'}
briefs=[('brief '+shape+' '+topic,phrase+' '+tip)
        for shape,phrases in shapes.items() for phrase in phrases for topic,tip in advice.items()]*26

vocab=sorted({term for q,_ in questions+briefs for term in features(q)})
tokens=['<pad>','<start>','<stop>']+sorted({t for _,a in questions+briefs for t in a.split()})
vi={word:i for i,word in enumerate(vocab)}
ti={word:i for i,word in enumerate(tokens)}


class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder=nn.EmbeddingBag(len(vocab),96,mode='sum')
        nn.init.normal_(self.encoder.weight,std=.06)
        self.bias=nn.Parameter(torch.zeros(96))
        self.embed=nn.Embedding(len(tokens),40)
        self.gru=nn.GRU(136,96,batch_first=True)
        self.out=nn.Linear(96,len(tokens))

    def forward(self,x,pos,prev):
        context=torch.tanh(self.encoder(x,pos)+self.bias)
        embedded=self.embed(prev)
        h,_=self.gru(torch.cat((embedded,context[:,None,:].expand(-1,prev.shape[1],-1)),2),context[None])
        return self.out(h)


def encode(data):
    return [([vi[f] for f in features(q)], [1]+[ti[t] for t in a.split()]+[2]) for q,a in data]


def batches(data):
    rng.shuffle(data)
    for i in range(0,len(data),192):
        rows=data[i:i+192]
        xs,ys=zip(*rows)
        pad=max(map(len,ys))
        y=torch.tensor([z+[0]*(pad-len(z)) for z in ys])
        offsets=torch.tensor([0]+list(map(len,xs[:-1]))).cumsum(0)
        yield torch.tensor([f for row in xs for f in row]),offsets,y


net=Model()
opt=torch.optim.AdamW(net.parameters(),lr=.008)
loss_fn=nn.CrossEntropyLoss(ignore_index=0)
qas,descriptions=encode(questions),encode(briefs)
for epoch in range(13):
    net.train()
    losses=[]
    for corpus in (qas,descriptions):
        total=0
        for x,pos,y in batches(corpus):
            opt.zero_grad()
            pred=net(x,pos,y[:,:-1])
            loss=loss_fn(pred.flatten(0,1),y[:,1:].flatten())
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
            total+=loss.item()*len(y)
        losses.append(round(total/len(corpus),4))
    if epoch==8: opt.param_groups[0]['lr']=.002
    print(epoch+1,losses,flush=True)
    if epoch in (5,12):
        np.savez_compressed('app/boost_gru.npz',vocab=vocab,tokens=tokens,
                            **{k:v.detach().numpy() for k,v in net.state_dict().items()})
print('Training pairs',len(qas),len(descriptions),'parameters',sum(p.numel() for p in net.parameters()))
