"""City-level rollout inference, checkout incident accounting and backtested monitoring."""
from itertools import combinations, permutations
import numpy as np
from scipy.stats import t


def contrast(x, early):
    """Welch interval on the nine independent city changes, not individual orders."""
    a, b = x[early], x[~early]
    v, w = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    df = (v+w)**2/(v*v/(len(a)-1)+w*w/(len(b)-1))
    effect = a.mean()-b.mean()
    margin = t.ppf(.975, df)*np.sqrt(v+w)
    return np.array([effect, effect-margin, effect+margin])


def rollout(db):
    cohort = db.execute("select distinct city,launch from city_week order by city").fetchall()
    early = np.array([d.month==6 for _,d in cohort])
    def panel(field):
        return np.array(db.execute(f"select {field} from city_week where week<=16 order by city,week").fetchall(),float).reshape(9,16)

    spend, attributed = [x[early,8:].sum() for x in (panel('spend'),panel('revenue'))]
    out = dict(spend=spend, attributed=attributed, naive=attributed/spend)
    for field in ('orders','gmv'):
        y = panel(field)
        pre, post = y[:,:8], y[:,8:]
        changes = post.mean(1)-pre.mean(1)
        estimate = contrast(changes, early)
        slopes = np.polyfit(np.arange(8),pre.T,1)[0]
        # Hypothetical reassignment diagnostic only. Rollout was not randomized.
        placebo = pre[:,4:].mean(1)-pre[:,:4].mean(1)
        assignments = [np.isin(np.arange(9),a) for a in combinations(range(9),4)]
        perm = [abs(changes[m].mean()-changes[~m].mean()) for m in assignments]
        loo = [changes[early & (np.arange(9)!=i)].mean()-changes[~early & (np.arange(9)!=i)].mean() for i in range(9)]
        out[field] = dict(per_week=estimate.tolist(),total=(estimate*32).tolist(),
            pre_slope=contrast(slopes, early).tolist(),placebo=contrast(placebo, early).tolist(),
            permutation_p=float(np.mean(np.array(perm)>=abs(estimate[0])-1e-8)),
            leave_one_out=[min(loo),max(loo)],
            trim=contrast(post[:,:7].mean(1)-pre[:,:7].mean(1),early)[0],
            early=y[early].mean(0).tolist(),late=y[~early].mean(0).tolist())
    out['iroas'] = (np.array(out['gmv']['total'])/spend).tolist()
    out['windows'] = db.execute("""select h,count(*),sum(gmv)/(select sum(cost) from f_clicks)
        from last_touch cross join (values (6),(24),(72),(168)) v(h)
        where hours<=h group by h order by h""").fetchall()
    return out


def incident(db):
    rows = db.execute("""select traffic,cvr,aov,orders,gmv,attempts,failed from city_week
        where city='Kolkata' and week between 20 and 22 order by week""").fetchall()
    before, after = np.array([x[:3] for x in rows[:2]],float)
    # Shapley decomposition averages over all six possible replacement orders.
    parts = np.zeros(3)
    for order in permutations(range(3)):
        x = before.copy()
        for j in order:
            prev = x.prod()
            x[j] = after[j]
            parts[j] += (x.prod()-prev)/6
    assert abs(parts.sum()-float(rows[1][4]-rows[0][4]))<.001
    groups = db.execute("""select week,app_version,sum(attempts),sum(failed),sum(orders),sum(failed_value)
        from checkout where city='Kolkata' and week in (20,21,22) and platform='android'
        and payment_method='UPI' group by all order by week,app_version""").fetchall()
    bad = next(g for g in groups if g[1]=='7.4.0')
    base = next(g for g in groups if g[0]==20)
    # Apply the normal failure probability, then allow for cancellation after payment.
    excess = bad[3]-bad[2]*base[3]/base[2]
    saved = excess*base[4]/(base[2]-base[3])
    loss = saved*float(bad[5])/bad[3]
    return dict(rows=rows, bridge=parts.tolist(),groups=groups,excess=excess,
                saved=saved,loss=loss,share=loss/float(rows[0][4]-rows[1][4]))


def monitoring(db):
    alerts=[]
    panel=db.execute("""select city,week,gmv,failed/attempts from city_week order by city,week""").fetchall()
    for city in sorted({r[0] for r in panel}):
        y=np.array([r[2:] for r in panel if r[0]==city],float)
        for k in range(6,len(y)):
            hist=y[k-6:k]
            for j,metric in enumerate(('GMV','Payment failure rate')):
                avg,sd=hist[:,j].mean(),hist[:,j].std(ddof=1)
                z=(y[k,j]-avg)/max(sd,1e-9)
                if (j==0 and z < -3) or (j==1 and z>3):
                    alerts.append(dict(city=city,week=k+1,metric=metric,z=z,actual=y[k,j],baseline=avg))
    series=np.array([sum(float(r[2]) for r in panel if r[1]==w) for w in range(1,27)])
    # Use only past weeks at each origin. Calibrate the band on weeks 5-18.
    errors=np.array([series[i]-series[i-4:i].mean() for i in range(4,len(series))])
    radius=np.quantile(abs(errors[:14]),.9,method='higher')
    point=series[-4:].mean()
    forecast=dict(point=point,low=point-radius,high=point+radius,mae=abs(errors[-8:]).mean(),
                  coverage=np.mean(abs(errors[-8:])<=radius))
    return dict(alerts=sorted(alerts,key=lambda x:-abs(x['z'])),forecast=forecast)
