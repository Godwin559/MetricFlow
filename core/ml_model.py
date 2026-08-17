import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from django.db.models import Sum
from django.db.models.functions import TruncDate, Lower
from .models import Order

def predict_future_sales():
    # 1. കാറ്റഗറികൾ Small letters ആക്കി Uniquely എടുക്കുക
    orders = Order.objects.all()
    categories = set([o.category.strip().title() for o in orders if o.category])
    
    category_predictions = {}
    total_predicted_all = 0

    for cat in categories:
        # ഓരോ കാറ്റഗറിയുടെയും ഡാറ്റ എടുക്കുക
        daily_sales = (
            Order.objects.filter(category__iexact=cat)
            .annotate(date=TruncDate('created_at'))
            .values('date')
            .annotate(total_amount=Sum('amount'))
            .order_by('-date')[:7]
        )

        if len(daily_sales) < 1:
            continue

        daily_sales = list(reversed(daily_sales))

        data = [{'day_index': i + 1, 'amount': float(item['total_amount'])} for i, item in enumerate(daily_sales)]
        df = pd.DataFrame(data)

        if len(df) == 1:
            # 1 ദിവസം ഡാറ്റ ഉള്ളപ്പോൾ 7 ദിവസത്തേക്ക് പ്രെഡിക്റ്റ് ചെയ്യുന്നു
            pred_amount = round(df['amount'].iloc[0] * 1.05 * 7, 2)
        else:
            X = df[['day_index']]
            y = df['amount']
            model = LinearRegression()
            model.fit(X, y)

            last_day = len(daily_sales)
            next_7_days = np.array([[last_day + i] for i in range(1, 8)])
            preds = model.predict(next_7_days)

            # റിയലിസ്റ്റിക് തുക മാത്രം പ്രെഡിക്റ്റ് ചെയ്യാൻ
            avg_val = df['amount'].mean()
            cleaned_preds = [p if (p > 0 and p < avg_val * 3) else avg_val for p in preds]
            pred_amount = round(sum(cleaned_preds), 2)

        category_predictions[cat] = pred_amount
        total_predicted_all += pred_amount

    return {
        "categories": category_predictions,
        "total_next_week_prediction": round(total_predicted_all, 2)
    }