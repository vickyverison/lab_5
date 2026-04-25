import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output

df = pd.read_csv('weather2026.csv')
df.columns = df.columns.str.strip()

df['хмарність'] = (
    df['хмарність']
    .str.replace('%', '', regex=False)
    .astype(float)
)

df['денна температура повітря'] = (
    df['денна температура повітря']
    .str.replace('°C', '', regex=False)
    .astype(float)
)

df['нічна температура повітря'] = (
    df['нічна температура повітря']
    .str.replace('°C', '', regex=False)
    .astype(float)
)

df['сила вітру'] = (
    df['сила вітру']
    .str.replace('м/с', '', regex=False)
    .str.strip()
    .astype(float)
)

df['опади'] = (
    df['опади']
    .replace('-', '0')
    .str.replace('м.м.', '', regex=False)
    .str.strip()
    .astype(float)
)

df['період'] = df['період'].fillna('2025-03')

df['дата'] = pd.to_datetime(
    df['період'] + '-' + df['день'].astype(str),
    format='%Y-%m-%d'
)

df['місяць'] = df['дата'].dt.strftime('%Y-%m')
df['назва_місяця'] = df['дата'].dt.strftime('%B %Y')

df['відхилення температур'] = (
    df['денна температура повітря'] - df['нічна температура повітря']
)

df['день_з_опадами'] = np.where(df['опади'] > 0, 'Є опади', 'Без опадів')

df['категорія хмарності'] = pd.cut(
    df['хмарність'],
    bins=[-np.inf, 35, 70, np.inf],
    labels=['Сонячний', 'Мінлива хмарність', 'Хмарний'],
    right=False
)

df['розмір бульбашки'] = df['опади'].where(df['опади'] > 0, 0.3) * 10
df = df.sort_values(['місяць', 'день']).reset_index(drop=True)

month_options = (
    df[['місяць', 'назва_місяця']]
    .drop_duplicates()
    .sort_values('місяць')
)

cloud_by_month = (
    df.groupby(['місяць', 'категорія хмарності'], as_index=False)
      .size()
      .rename(columns={'size': 'кількість днів'})
)

precip_by_month = (
    df.assign(день_з_опадами_num=(df['опади'] > 0).astype(int))
      .groupby('місяць', as_index=False)['день_з_опадами_num']
      .sum()
      .rename(columns={'день_з_опадами_num': 'днів з опадами'})
)

sunburst_df = (
    df.groupby(['місяць', 'категорія хмарності'], as_index=False)
      .size()
      .rename(columns={'size': 'кількість'})
)

def make_main_figure(selected_month, chart_type):
    dff = df[df['місяць'] == selected_month].sort_values('день')

    if chart_type == 'temp':
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dff['день'],
            y=dff['денна температура повітря'],
            mode='lines+markers',
            name='Денна температура'
        ))
        fig.add_trace(go.Scatter(
            x=dff['день'],
            y=dff['нічна температура повітря'],
            mode='lines+markers',
            name='Нічна температура'
        ))
        fig.update_layout(
            title=f'Зміна денної та нічної температури за {selected_month}',
            xaxis_title='День',
            yaxis_title='Температура, °C'
        )
        return fig

    if chart_type == 'cloud':
        fig = px.line(
            dff,
            x='день',
            y='хмарність',
            markers=True,
            title=f'Хмарність за {selected_month}'
        )
        fig.update_layout(
            xaxis_title='День',
            yaxis_title='Хмарність, %'
        )
        return fig

    if chart_type == 'wind':
        fig = px.bar(
            dff,
            x='день',
            y='сила вітру',
            title=f'Сила вітру за {selected_month}'
        )
        fig.update_layout(
            xaxis_title='День',
            yaxis_title='Сила вітру, м/с'
        )
        return fig

    fig = px.scatter(
        dff,
        x='день',
        y='денна температура повітря',
        size='розмір бульбашки',
        title=f'Денна температура та опади за {selected_month}',
        labels={
            'день': 'День',
            'денна температура повітря': 'Денна температура, °C',
            'розмір бульбашки': 'Опади'
        },
        size_max=40
    )
    fig.update_traces(
        marker=dict(opacity=0.7, line=dict(width=1, color='black'))
    )
    return fig

def make_analytics_figure(selected_month, analytics_type):
    dff = df[df['місяць'] == selected_month].sort_values('день')

    if analytics_type == 'hist':
        fig = px.histogram(
            dff,
            x='відхилення температур',
            nbins=10,
            title=f'Гістограма відхилення нічної температури від денної за {selected_month}'
        )
        fig.update_layout(
            xaxis_title='Різниця температур, °C',
            yaxis_title='Кількість днів'
        )
        return fig

    if analytics_type == 'stacked':
        fig = px.bar(
            cloud_by_month,
            x='місяць',
            y='кількість днів',
            color='категорія хмарності',
            barmode='stack',
            title='Кількість днів кожного типу хмарності по місяцях'
        )
        fig.update_layout(
            xaxis_title='Місяць',
            yaxis_title='Кількість днів'
        )
        return fig

    if analytics_type == 'sunburst':
        fig = px.sunburst(
            sunburst_df,
            path=['місяць', 'категорія хмарності'],
            values='кількість',
            title='Розподіл сонячних, хмарних та мінливо хмарних днів'
        )
        return fig

    fig = px.pie(
        precip_by_month,
        names='місяць',
        values='днів з опадами',
        title='Кількість днів з опадами по місяцях за весь період'
    )
    return fig

app = Dash(__name__)

app.layout = html.Div([
    html.H1('Лабораторна робота №5'),
    html.H3('Виконавець: Кузьменко Вікторія Олександрівна | Група: К-25'),

    html.Label('Оберіть місяць'),
    dcc.Dropdown(
        id='month-dropdown',
        options=[
            {'label': row['назва_місяця'], 'value': row['місяць']}
            for _, row in month_options.iterrows()
        ],
        value=month_options['місяць'].iloc[0],
        clearable=False
    ),

    html.Br(),

    html.Label('Оберіть основний графік'),
    dcc.Dropdown(
        id='chart-dropdown',
        options=[
            {'label': 'Денна і нічна температура', 'value': 'temp'},
            {'label': 'Хмарність', 'value': 'cloud'},
            {'label': 'Сила вітру', 'value': 'wind'},
            {'label': 'Бульбашковий графік температури та опадів', 'value': 'bubble'}
        ],
        value='temp',
        clearable=False
    ),

    html.Br(),

    html.Label('Оберіть аналітику'),
    dcc.Dropdown(
        id='analytics-dropdown',
        options=[
            {'label': 'Гістограма відхилення температур', 'value': 'hist'},
            {'label': 'Стовпчикова діаграма з накопиченням', 'value': 'stacked'},
            {'label': 'Діаграма сонячного вибуху', 'value': 'sunburst'},
            {'label': 'Кругова діаграма днів з опадами', 'value': 'pie'}
        ],
        value='hist',
        clearable=False
    ),

    html.Br(),
    dcc.Graph(id='main-chart'),
    dcc.Graph(id='analytics-chart')
])

@app.callback(
    Output('main-chart', 'figure'),
    Output('analytics-chart', 'figure'),
    Input('month-dropdown', 'value'),
    Input('chart-dropdown', 'value'),
    Input('analytics-dropdown', 'value')
)
def update_graphs(selected_month, chart_type, analytics_type):
    main_fig = make_main_figure(selected_month, chart_type)
    analytics_fig = make_analytics_figure(selected_month, analytics_type)
    return main_fig, analytics_fig

if __name__ == '__main__':
    app.run(debug=False)
