from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="ActiveShop · 2025", layout="wide")
data = Path(__file__).resolve().parents[1] / "data/processed"
sales = pd.read_csv(data / "sales.csv", parse_dates=["order_date"])
teal = "#00796C"
blue = "#33628C"


def number(value, digits=2):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def bars(values, label, color=teal):
    # Явно задаём начало шкалы и место для полных названий товаров.
    key = values.index.name
    table = values.rename(label).reset_index()
    st.vega_lite_chart(
        table,
        {
            "mark": {"type": "bar", "color": color, "cornerRadiusEnd": 3},
            "encoding": {
                "y": {
                    "field": key,
                    "type": "nominal",
                    "sort": None,
                    "axis": {"labelLimit": 230, "title": None},
                },
                "x": {
                    "field": label,
                    "type": "quantitative",
                    "scale": {"domainMin": 0},
                },
                "tooltip": [
                    {"field": key, "type": "nominal"},
                    {"field": label, "type": "quantitative", "format": ",.2f"},
                ],
            },
            "height": max(110, 36 * len(values)),
        },
        width="stretch",
    )


def overview():
    st.title("Обзор продаж")
    st.caption(
        "Только доставленные заказы • Период по дате оформления • Фильтр действует на этой странице"
    )
    start = sales.order_date.min().date()
    end = sales.order_date.max().date()
    dates = st.date_input(
        "Период обзора",
        (start, end),
        min_value=start,
        max_value=end,
        format="DD.MM.YYYY",
        width=310,
    )
    if len(dates) != 2:
        st.info("Укажите конец периода.")
        return
    selected = sales[sales.order_date.dt.date.between(*dates)]
    if selected.empty:
        st.info("За этот период доставленных заказов нет.")
        return
    revenue = selected.order_amount.sum()
    profit = selected.profit.sum()
    a, b, c = st.columns(3)
    a.metric("Выручка", number(revenue), border=True)
    b.metric("Валовая прибыль", number(profit), border=True)
    c.metric("Валовая маржа", number(100 * profit / revenue) + " %", border=True)
    a, b, c = st.columns(3)
    a.metric("Заказы", number(len(selected), 0), border=True)
    b.metric("Покупатели", number(selected.customer_id.nunique(), 0), border=True)
    c.metric("Средний чек", number(selected.order_amount.mean()), border=True)
    st.subheader("Динамика выручки")
    period = st.radio(
        "Группировка",
        ["По месяцам", "По дням"],
        horizontal=True,
        index=1 if (dates[1] - dates[0]).days < 32 else 0,
    )
    daily = selected.groupby("order_date").order_amount.sum()
    values = daily.reindex(pd.date_range(*dates), fill_value=0)
    if period == "По месяцам":
        values = values.groupby(values.index.strftime("%Y-%m")).sum()
    else:
        values.index = values.index.strftime("%Y-%m-%d")
    values.index.name = "Период"
    st.bar_chart(values.round(2).rename("Выручка"), color=teal, height=280)
    st.write(
        f"Максимум за выбранный период — **{number(values.max())}** ({values.idxmax()})."
    )
    st.caption(
        "Валовая прибыль равна выручке после скидок за вычетом себестоимости товаров. Маржа — доля этой прибыли в выручке."
    )


def report():
    st.title("Продажи за 2025 год")
    st.caption(
        "Доставленные заказы • По дате оформления • Оба фильтра действуют на всю страницу"
    )
    items = pd.read_csv(data / "sales_items.csv")
    left, right = st.columns(2)
    region = left.selectbox("Регион", ["Все регионы"] + sorted(items.region.unique()))
    category = right.selectbox(
        "Категория", ["Все категории"] + sorted(items.category.unique())
    )
    if region != "Все регионы":
        items = items[items.region == region]
    if category != "Все категории":
        items = items[items.category == category]
    if items.empty:
        st.info("Нет продаж для выбранного сочетания.")
        return
    total = items.revenue.sum()
    a, b, c = st.columns(3)
    a.metric("Выручка", number(total), border=True)
    b.metric("Валовая прибыль", number(items.profit.sum()), border=True)
    c.metric("Продано единиц", number(items.quantity.sum(), 0), border=True)
    items = items.merge(
        sales[["order_id", "order_date"]], on="order_id", validate="many_to_one"
    )
    months = (
        items.groupby(items.order_date.dt.month)
        .revenue.sum()
        .reindex(range(1, 13), fill_value=0)
    )
    months.index = pd.Index(
        "Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек".split(), name="Месяц"
    )
    st.subheader("Выручка по месяцам")
    st.bar_chart(months.round(2).rename("Выручка"), sort=False, color=teal, height=245)
    st.write(
        f"Максимальная выручка за месяц — **{number(months.max())}** ({months.idxmax()})."
    )
    left, right = st.columns(2)
    for col, key, title in [
        (left, "category", "Категории"),
        (right, "region", "Регионы"),
    ]:
        with col:
            st.subheader(title)
            amounts = items.groupby(key).revenue.sum().sort_values(ascending=False)
            bars(amounts.round(2).rename_axis(title), "Выручка", blue)
            if len(amounts) > 1:
                st.caption(
                    f"{amounts.idxmax()} — {number(100 * amounts.max() / total)}% выбранной выручки."
                )
    st.subheader("Товары по выручке")
    goods = items.groupby("product_name").revenue.sum().nlargest(8)
    bars(goods.round(2).rename_axis("Товар"), "Выручка")
    st.write(f"Лидер по выручке — **{goods.idxmax()}** · {number(goods.max())}.")
    st.caption(
        "Скидка распределена по позициям пропорционально их стоимости. При выборе категории учитываются только её товары."
    )


def customers():
    st.title("Клиенты и маркетинг")
    st.caption("2025 год • Конверсия по всем сессиям • Продажи по доставленным заказам")
    traffic = pd.read_csv(data / "channels.csv").sort_values("pct", ascending=False)
    traffic.columns = ["Канал", "Сессии", "Заказы", "Конверсия, %"]
    st.subheader("От сессии к заказу")
    winner = traffic.iloc[0]
    volume = traffic.loc[traffic.Заказы.idxmax()]
    st.write(
        f"Самая высокая конверсия у **{winner.Канал}** ({number(winner['Конверсия, %'])}%). Больше всего оформлений у **{volume.Канал}** ({number(volume.Заказы, 0)})."
    )
    st.dataframe(traffic.round(2), hide_index=True, width="stretch")
    st.caption(
        "Конверсия — доля сессий с оформлением заказа любого статуса. «Неизвестно» объединяет сессии без указанного канала."
    )
    st.subheader("Покупатели и заказы")
    section = st.radio(
        "Разрез", ["Покупки", "Лояльность", "Промокоды"], horizontal=True
    )
    key, label, note = {
        "Покупки": (
            "purchase",
            "Покупка",
            "Первая покупка — первый доставленный заказ клиента среди оформленных в 2025 году. Более ранняя история неизвестна.",
        ),
        "Лояльность": (
            "loyalty_level",
            "Уровень",
            "Уровень взят из карточки клиента. Истории изменений уровня нет.",
        ),
        "Промокоды": (
            "promo_code",
            "Промокод",
            "Различия в среднем чеке могут зависеть от состава корзины. По ним нельзя определить эффект скидки.",
        ),
    }[section]
    table = (
        sales.groupby(key)
        .order_amount.agg(["size", "mean", "sum"])
        .sort_values("size", ascending=False)
    )
    table.columns = ["Заказы", "Средний чек", "Выручка"]
    st.dataframe(table.rename_axis(label).round(2), width="stretch")
    st.caption(note)
    if section == "Покупки":
        with st.expander("Новые и лояльные покупатели"):
            registrations = pd.read_csv(
                data / "customers.csv", usecols=["customer_id", "signup_date"]
            )
            buyers = sales.merge(
                registrations, on="customer_id", validate="many_to_one"
            )
            new = buyers.signup_date.str.startswith("2025")
            repeat = buyers.customer_id.duplicated(keep=False)
            buyers["Группа"] = new.map({True: "Новые", False: "Лояльные"})
            comparison = (
                buyers[new | repeat]
                .groupby("Группа")
                .agg(
                    Покупатели=("customer_id", "nunique"),
                    Заказы=("order_id", "size"),
                    Чек=("order_amount", "mean"),
                )
            )
            st.dataframe(
                comparison.rename(columns={"Чек": "Средний чек"}).round(2),
                width="stretch",
            )
            st.caption(
                "Новые зарегистрировались в 2025 году. Лояльные зарегистрировались раньше и сделали минимум две покупки за год. В группе новых всего три человека, поэтому разницу в чеках нельзя обобщать."
            )
    st.subheader("Топ-10 покупателей по выручке")
    top = sales.groupby("customer_id").order_amount.sum().nlargest(10)
    st.write(
        f"Эти покупатели принесли **{number(100 * top.sum() / sales.order_amount.sum())}%** годовой выручки."
    )
    bars(top.round(2).rename_axis("Клиент"), "Выручка", blue)


def experiment():
    st.title("A/B-тест оформления")
    groups = pd.read_csv(data / "experiment.csv")
    groups.columns = ["Вариант", "Клиенты", "Заказы", "Конверсия, %"]
    r = pd.read_csv(data / "test.csv").iloc[0]
    st.caption(
        f"{number(groups.Клиенты.sum(), 0)} клиентов • Первая сессия за 2025 год • A — прежняя версия, B — новая"
    )
    st.write(
        "Конверсия — доля клиентов, оформивших заказ в первой сессии. Включены также отменённые и возвращённые заказы."
    )
    a, b, c = st.columns(3)
    a.metric("Разница B − A", number(r.delta) + " п.п.", border=True)
    b.metric("95% интервал, п.п.", f"{number(r.low)} … {number(r.high)}", border=True)
    c.metric("p-value", number(r.p, 6), border=True)
    st.dataframe(groups.round(2), hide_index=True, width="stretch")
    bars(groups.set_index("Вариант")["Конверсия, %"].round(2), "Конверсия, %")
    if r.p < 0.05 and r.low > 0:
        st.success(
            f"В тесте конверсия B выше. При похожем трафике оценка составляет около {round(r.delta * 10)} дополнительных оформлений на 1 000 первых сессий. Границы 95% интервала — от {round(r.low * 10)} до {round(r.high * 10)}."
        )
        st.write(
            "Рекомендуем внедрять B постепенно и отдельно контролировать доставки, возвраты и валовую прибыль."
        )
    elif r.p < 0.05 and r.high < 0:
        st.warning("В тесте конверсия A выше. Рекомендуем сохранить A.")
    else:
        st.info("Данных недостаточно для уверенного выбора версии.")
    with st.expander("Как проверяли гипотезу"):
        st.write(
            "H₀ — конверсии одинаковы. H₁ — конверсии различаются. Использовали двусторонний z-тест двух долей при уровне значимости 5%. Интервал разности рассчитан методом Ньюкомба. Каждый клиент учтён один раз."
        )


st.sidebar.title("ActiveShop")
st.sidebar.caption("Спортивные товары · 2025")
page = st.navigation(
    [
        st.Page(overview, title="Обзор", icon=":material/dashboard:", default=True),
        st.Page(
            report, title="Продажи", icon=":material/bar_chart:", url_path="report"
        ),
        st.Page(
            customers,
            title="Клиенты и маркетинг",
            icon=":material/groups:",
            url_path="customers",
        ),
        st.Page(
            experiment,
            title="A/B-тест",
            icon=":material/science:",
            url_path="experiment",
        ),
    ]
)
st.sidebar.divider()
st.sidebar.caption(
    "Учебные данные за январь — декабрь 2025 года. Суммы приведены в денежных единицах исходных таблиц."
)
page.run()
