import pandas as pd
from sklearn.linear_model import LinearRegression
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "crop_prices.csv"

if DATA_PATH.exists():
    data = pd.read_csv(DATA_PATH)
else:
    data = pd.DataFrame(
        {
            "month": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
            "price": [120, 118, 122, 128, 135, 142, 148, 146, 140, 134, 129, 125],
        }
    )

X = data[["month"]]
y = data["price"]

model = LinearRegression()
model.fit(X,y)

def predict_price(month):

    prediction = model.predict([[month]])

    return float(prediction[0])