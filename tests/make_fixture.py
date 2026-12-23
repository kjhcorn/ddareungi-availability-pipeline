"""테스트용 가짜 응답을 만듭니다. 실제 API 응답 형식만 흉내 낸 값이며, 분석에 쓰지 않습니다."""
import json, random
random.seed(0)
def page(start, n):
    rows=[]
    for i in range(start, start+n):
        rack=random.choice([10,15,20])
        bikes=random.choice([0,0,1,3,5,8,12,20,22])
        rows.append({"rackTotCnt":str(rack),"stationName":f"{i}. 테스트대여소{i}","parkingBikeTotCnt":str(bikes),
                     "shared":str(round(bikes/rack*100)),"stationLatitude":f"{37.5+random.random()*0.1:.6f}",
                     "stationLongitude":f"{126.9+random.random()*0.2:.6f}","stationId":f"ST-{i}"})
    return {"rentBikeStatus":{"list_total_count":n,"RESULT":{"CODE":"INFO-000","MESSAGE":"정상 처리되었습니다."},"row":rows}}
json.dump(page(1,1000),open("tests/fixtures/page1.json","w"),ensure_ascii=False)
json.dump(page(1001,1000),open("tests/fixtures/page2.json","w"),ensure_ascii=False)
json.dump(page(2001,700),open("tests/fixtures/page3.json","w"),ensure_ascii=False)
json.dump({"CODE":"INFO-200","MESSAGE":"해당하는 데이터가 없습니다."},open("tests/fixtures/empty.json","w"),ensure_ascii=False)
