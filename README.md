# kosis-overseas-sales

면세점 포함·제외 해외 판매액은 [KOSIS 온라인쇼핑 해외직접판매액](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1KE10081)을 사용합니다.

`data/bis_quarterly_exchange_rates.csv`는 [BIS Bilateral exchange rates](https://data.bis.org/topics/XRU)에서 2026년 12월 6일 확인한 2023년 4분기~2026년 3분기 분기 평균 환율입니다. `units_per_usd`는 달러당 통화 단위입니다. BIS `WS_XRU`의 분기(`Q`)·기간 평균(`A`) 계열에서 원·위안·엔을 추출했습니다. 분기별 면세점 제외 판매액을 현지 통화로 환산한 뒤 4분기 합계의 증감률을 계산합니다.
