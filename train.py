"""Small bilingual intent router. Only read-only, local tools can be selected."""
import json
import math
from pathlib import Path
from collections import Counter

training={
 "sales":["satışları incele","son 12 haftada satışları düşen mağazalar","mağaza kapasite sorunlarını göster","kapasite ve satış raporu","Ankara satış rakamları","retail sales report","compare store sales and capacity","which outlets are losing sales","show store capacity","Mercek analiz","sales"],
 "forecast":["temmuz tahmini","Ankara denim talep tahmini","gelecek ay kaç adet bekleniyor","tahmin raporunu göster","temmuz ayında talep","July demand forecast","predict next month","show demand projections","Pusula forecast","expected July units"],
 "returns":["iade kodu süresi","iade işlemi kaç saat geçerli","iade numarası","ürün iade şartları","iade kodu ne zaman biter","return policy","how long is the return code valid","return code expiration","return a purchase","refund code"],
 "delivery":["kargo ne zaman gelir","standart teslimat süresi","kaç günde teslim edilir","kargo kaç iş günü","paketim ne zaman ulaşır","delivery time","shipping policy","parcel delivery","how long does shipping take","arrival time of package"]}
test={"sales":["satış düşüşünü özetle","show sales figures","hangi mağazaların kapasitesi arttı","outlet capacity last quarter"],
"forecast":["temmuz ayı öngörüsü","next month demand","talep tahminini oku","July forecast please"],
"returns":["iadeyi kaç saatte yaparım","how to return this","iade kodumun geçerliliği","refund expiry"],
"delivery":["kargom nerede","how many shipping days","teslimat ne kadar sürer","parcel arrival date"]}
def grams(q):
    s=" "+q.lower().replace("̇","").replace("ı","i")+" "
    return Counter(s[i:i+3] for i in range(len(s)-2))

def normalize(c):
    norm=math.sqrt(sum(v*v for v in c.values())) or 1
    return {k:v/norm for k,v in c.items()}

centers={label:normalize(sum((grams(q) for q in qs),Counter())) for label,qs in training.items()}
def classify(q):
    features=normalize(grams(q))
    score,label=max((sum(v*center.get(k,0) for k,v in features.items()),label) for label,center in centers.items())
    return label if score>=.18 else None

if __name__=="__main__":
    assert not set(sum(training.values(),[]))&set(sum(test.values(),[]))
    trace=[dict(query=q,expected=k,prediction=classify(q)) for k,qs in test.items() for q in qs]
    result=dict(hits=sum(r["prediction"]==r["expected"] for r in trace),total=len(trace),trace=trace)
    Path("web/intent.json").write_text(json.dumps(dict(centers=centers,threshold=.18,result=result),ensure_ascii=False),encoding="utf8")
    print(result["hits"],result["total"])
