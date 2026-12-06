# 한국의 온라인 해외 판매, 중국이 정말 1위일까?

[KOSIS 지역별·상품군별 온라인쇼핑 해외직접판매액](https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1KE10081)으로 면세점 포함·제외 판매 비중과 시장 순위를 비교합니다. 두 번째 차트는 판매액을 온라인 면세점 화장품, 그 외 온라인 면세점 상품, 면세점 제외 판매로 나눕니다.

## 실행

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

`data/kosis_overseas_sales_clean.csv`는 저장소에 포함되어 있습니다. 원본에서 정리 파일을 다시 만들려면 `python preprocess.py`를 실행합니다.
