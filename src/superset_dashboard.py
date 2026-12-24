from superset.app import create_app

app = create_app()
ctx = app.app_context()
ctx.push()
from superset import db
from superset.models.core import Database
from superset.connectors.sqla.models import SqlaTable, TableColumn
from superset.models.slice import Slice
from superset.models.dashboard import Dashboard

import json, sys
from sqlalchemy import create_engine

uri = sys.stdin.readline().strip()
engine = create_engine(uri)
with engine.connect() as con:
    print(con.execute("SELECT COUNT(*) FROM v_order_analytics").scalar())
if db.session.query(Dashboard).filter_by(slug="activeshop-2025").first():
    sys.exit()
database = Database(database_name="ActiveShop MySQL")
database.set_sqlalchemy_uri(uri)
db.session.add(database)
db.session.flush()
dash = Dashboard(
    dashboard_title="ActiveShop · Продажи за 2025 год",
    slug="activeshop-2025",
    published=False,
)
db.session.add(dash)
layout = {"DASHBOARD_VERSION_KEY": "v2"}


def node(id, typ, parents, meta):
    layout[id] = dict(id=id, type=typ, parents=parents, meta=meta, children=[])
    if parents:
        layout[parents[-1]]["children"].append(id)


root = "ROOT_ID"
grid = "GRID_ID"
node(root, "ROOT", [], {})
node(grid, "GRID", [root], {})
node("HEADER_ID", "HEADER", [], dict(text=dash.dashboard_title))
for row in range(2):
    node(
        "ROW-" + str(row),
        "ROW",
        [root, grid],
        dict(background="BACKGROUND_TRANSPARENT"),
    )
queries = [
    (
        "Выручка",
        "Итого",
        "SELECT 'Год' AS dim, SUM(order_amount) AS val FROM v_order_analytics",
        4,
    ),
    (
        "Выручка по месяцам",
        "Месяц",
        "SELECT DATE_FORMAT(order_date,'%Y-%m') AS dim, SUM(order_amount) AS val FROM v_order_analytics GROUP BY 1",
        8,
    ),
    (
        "Категории",
        "Категория",
        "SELECT category AS dim,SUM(net_revenue) AS val FROM v_item_analytics GROUP BY 1",
        4,
    ),
    (
        "Регионы",
        "Регион",
        "SELECT region AS dim,SUM(order_amount) AS val FROM v_order_analytics GROUP BY 1",
        4,
    ),
    (
        "Конверсия, %",
        "Канал",
        "SELECT COALESCE(channel,'Неизвестно') AS dim,100*AVG(converted) AS val FROM sessions GROUP BY 1",
        4,
    ),
]
for n, (title, label, sql, width) in enumerate(queries):
    t = SqlaTable(
        table_name="ActiveShop " + label,
        database=database,
        schema="activeshop",
        sql=sql,
    )
    t.columns = [
        TableColumn(
            column_name="dim", verbose_name=label, type="VARCHAR", groupby=True
        ),
        TableColumn(column_name="val", type="DECIMAL", groupby=True),
    ]
    db.session.add(t)
    db.session.flush()
    metric = dict(
        expressionType="SIMPLE",
        column={"column_name": "val", "type": "DECIMAL"},
        aggregate="SUM",
        label="%" if n == 4 else "Выручка",
        hasCustomLabel=True,
    )
    viz = ["big_number_total", "echarts_timeseries_bar", "table", "table", "table"][n]
    params = dict(
        datasource=f"{t.id}__table",
        viz_type=viz,
        metrics=[metric],
        groupby=["dim"],
        row_limit=100,
        adhoc_filters=[],
        color_scheme="supersetColors",
        show_legend=False,
    )
    if n == 0:
        params.update(
            groupby=[], metric=metric, y_axis_format=",.2f", subheader="3 588 доставленных заказов"
        )
    if n == 1:
        params.update(
            x_axis="dim",
            groupby=[],
            x_axis_sort="name",
            x_axis_sort_asc=True,
            show_value=False,
            y_axis_format=",.0f",
        )
    if n > 1:
        params.update(
            query_mode="aggregate",
            order_desc=True,
            show_cell_bars=True,
            column_config={
                metric["label"]: {"d3NumberFormat": ",.2f", "showCellBars": True}
            },
        )
    s = Slice(
        slice_name=title,
        datasource_id=t.id,
        datasource_type="table",
        viz_type=viz,
        params=json.dumps(params),
    )
    db.session.add(s)
    db.session.flush()
    params["slice_id"] = s.id
    s.params = json.dumps(params)
    dash.slices.append(s)
    node(
        "CHART-" + str(s.id),
        "CHART",
        [root, grid, "ROW-" + str(int(n >= 2))],
        dict(
            width=width,
            height=35 if n < 2 else 44,
            chartId=s.id,
            sliceName=title,
            uuid=str(s.uuid),
        ),
    )
dash.position_json = json.dumps(layout)
dash.json_metadata = json.dumps(
    dict(color_scheme="supersetColors", native_filter_configuration=[])
)
db.session.commit()
print(dash.id)
