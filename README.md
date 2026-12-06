# kosis-overseas-sales

## EMS 요금 데이터

`data/ems_non_document_rates.csv`는 [우체국 EMS 비서류 요금표](https://ems.epost.go.kr/front.EmsDeliveryDelivery02.postal?paper=N)에서 2026년 12월 6일 확인한 중국·미국·일본의 배송비입니다. `weight_g`는 해당 요금 구간의 상한(그램)이며, 국가별 열은 추가운송수수료가 포함된 원화 요금입니다. 대시보드는 이 스냅샷을 읽고 통관비는 사용자 입력으로 반영합니다.
