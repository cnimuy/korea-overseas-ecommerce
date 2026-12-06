# 한국의 온라인 해외 판매, 중국이 정말 1위일까?

온라인 면세점 판매를 포함할 때와 제외할 때, 상품군별 주요 해외시장의 판매 비중과 순위가 어떻게 달라지는지 살펴봅니다. 중국·미국·일본의 면세점 제외 판매액 증감률도 원화 기준과 현지 통화 환산 기준으로 비교합니다.

## 데이터 출처

- 2023년 4분기~2026년 3분기 지역별·상품군별 해외직접판매액. [KOSIS 온라인쇼핑 해외직접판매액](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1KE10081)
- 같은 기간의 달러당 원·위안·엔 분기 평균 환율. `data/bis_quarterly_exchange_rates.csv`에 저장했으며, 2026년 12월 6일 확인했습니다. [BIS Bilateral exchange rates](https://data.bis.org/topics/XRU)

## 실행 방법

저장소 폴더에서 아래 명령을 실행합니다. 앱에 필요한 CSV는 `data/`에 포함돼 있습니다.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 배포 URL

[Streamlit 대시보드](https://korea-overseas-ecommerce.streamlit.app/)
