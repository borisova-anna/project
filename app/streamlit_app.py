from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="ActiveShop · 2025", layout="wide")
root = Path(__file__).resolve().parents[1]
data = root / "data/processed"
sales = pd.read_csv(data / "sales.csv", parse_dates=["order_date"])


def number(value):
    return f"{value:,.2f}".replace(",", " ").replace(".", ",")


def chart(name, caption):
    st.image(str(root / "images/charts" / (name + ".png")), width="stretch")
    st.caption(caption)


def overview():
    st.title("Обзор продаж")
    start = sales.order_date.min().date()
    end = sales.order_date.max().date()
    dates = st.date_input(
        "Период обзора",
        (start, end),
        min_value=start,
        max_value=end,
        format="DD.MM.YYYY",
    )
    if len(dates) != 2:
        st.info("Укажите конец периода.")
        return
    selected = sales[sales.order_date.dt.date.between(*dates)]
    if selected.empty:
        st.info("За этот период доставленных заказов нет.")
        return
    a, b, c = st.columns(3)
    a.metric("Выручка", number(selected.order_amount.sum()), border=True)
    b.metric("Валовая прибыль", number(selected.profit.sum()), border=True)
    c.metric("Средний чек", number(selected.order_amount.mean()), border=True)
    a, b = st.columns(2)
    a.metric("Доставленные заказы", len(selected), border=True)
    b.metric("Уникальные покупатели", selected.customer_id.nunique(), border=True)
    st.subheader("Выручка по дням")
    daily = selected.groupby("order_date").order_amount.sum()
    daily = daily.reindex(pd.date_range(*dates), fill_value=0)
    st.bar_chart(
        daily.rename("Выручка"),
        color="#00796C",
        x_label="Дата заказа",
        y_label="Выручка",
    )
    st.caption(
        "Период действует только на обзор. Прибыль учитывает себестоимость товаров."
    )


def report():
    st.title("Продажи за 2025 год")
    left, right = st.columns(2)
    with left:
        chart("months", "В декабре доставили 447 заказов, в январе — 235.")
        chart("products", "Pulse Leggings Basic принёс 69,4 тыс.")
    with right:
        chart("categories", "Apparel лидирует по выручке и валовой прибыли.")
        chart("regions", "Около четверти выручки пришлось на Юг.")


def customers():
    st.title("Клиенты и маркетинг")
    left, right = st.columns(2)
    with left:
        st.subheader("Топ-10 покупателей")
        top = sales.groupby("customer_id").order_amount.sum().nlargest(10)
        st.dataframe(top.rename_axis("Клиент").rename("Выручка").round(2))
    with right:
        chart(
            "channels",
            "Email лидирует по доле оформлений. Учитываем все сессии и заказы любого статуса.",
        )
    st.caption(
        "Первая покупка определяется в пределах 2025 года. История до начала года неизвестна."
    )
    for key, title in [
        ("purchase", "Первая и повторная покупки"),
        ("loyalty_level", "Уровень лояльности"),
        ("promo_code", "Промокоды"),
    ]:
        table = sales.groupby(key).order_amount.agg(["size", "mean", "sum"])
        table.columns = ["Заказы", "Средний чек", "Выручка"]
        st.dataframe(table.rename_axis(title).round(2), width="stretch")


def experiment():
    st.title("A/B-тест оформления")
    st.caption("Первая сессия каждого клиента · A — прежняя версия, B — новая")
    groups = pd.read_csv(data / "experiment.csv")
    groups.columns = ["Вариант", "Клиенты", "Заказы", "Конверсия, %"]
    result = pd.read_csv(data / "test.csv").iloc[0]
    a, b, c = st.columns(3)
    a.metric("Разница B − A", f"{result.delta:+.2f} п.п.")
    b.metric("p-value", f"{result.p:.6f}")
    c.metric("95% интервал, п.п.", f"{result.low:+.2f} … {result.high:+.2f}")
    left, right = st.columns(2)
    with left:
        st.dataframe(groups.round(2), hide_index=True)
        st.write(
            "Двусторонний z-тест двух долей при уровне значимости 5%. Интервал рассчитан методом Ньюкомба."
        )
        st.success(
            "B даёт примерно 85 дополнительных оформлений на 1 000 первых сессий. При внедрении стоит отслеживать доставки, возвраты и прибыль."
        )
    with right:
        chart("ab", "Конверсия означает создание заказа независимо от его статуса.")


st.sidebar.title("ActiveShop")
st.sidebar.caption("Спортивные товары · 2025")
page = st.navigation(
    [
        st.Page(overview, title="Overview", default=True),
        st.Page(report, title="Sales"),
        st.Page(customers, title="Customers & Marketing"),
        st.Page(experiment, title="A/B Test"),
    ]
)
page.run()
