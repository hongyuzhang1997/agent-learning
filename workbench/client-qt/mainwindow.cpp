#include "mainwindow.h"

#include <QAbstractItemView>
#include <QApplication>
#include <QBrush>
#include <QCloseEvent>
#include <QColor>
#include <QCoreApplication>
#include <QDir>
#include <QFileInfo>
#include <QFrame>
#include <QHash>
#include <QHeaderView>
#include <QHBoxLayout>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QJsonParseError>
#include <QJsonValue>
#include <QLabel>
#include <QLineEdit>
#include <QListWidget>
#include <QListWidgetItem>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QPixmap>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QSplitter>
#include <QStringList>
#include <QTableWidget>
#include <QTextBrowser>
#include <QTimer>
#include <QUrl>
#include <QVBoxLayout>
#include <QVariant>
#include <QDebug>

namespace {

QJsonObject parseJsonObject(QNetworkReply *reply, bool *ok = nullptr)
{
    const QByteArray body = reply->readAll();
    QJsonParseError error{};
    const QJsonDocument document = QJsonDocument::fromJson(body, &error);
    const bool valid = (error.error == QJsonParseError::NoError && document.isObject());
    if (ok) *ok = valid;
    return valid ? document.object() : QJsonObject();
}

QString runStatusText(const QString &status)
{
    if (status == QStringLiteral("running")) return QStringLiteral("运行中");
    if (status == QStringLiteral("completed")) return QStringLiteral("已完成");
    if (status == QStringLiteral("failed")) return QStringLiteral("失败");
    if (status == QStringLiteral("cancelled")) return QStringLiteral("已取消");
    return status;
}

QTableWidgetItem *readOnlyItem(const QString &text)
{
    auto *item = new QTableWidgetItem(text);
    item->setFlags(item->flags() & ~Qt::ItemIsEditable);
    return item;
}

} // namespace

MainWindow::MainWindow(const QString &apiBase, bool autoRun, const QString &screenshotPath, QWidget *parent)
    : QMainWindow(parent), m_apiBase(apiBase), m_autoRun(autoRun), m_screenshotPath(screenshotPath)
{
    while (m_apiBase.endsWith(QLatin1Char('/'))) m_apiBase.chop(1);
    m_network = new QNetworkAccessManager(this);
    buildUi();
    applyStyle();
    resize(1440, 920);
    setMinimumSize(1120, 720);
    setWindowTitle(QStringLiteral("SodiumTrike Workbench · Multi-Agent"));
    refreshRuns();
    if (m_autoRun) {
        QTimer::singleShot(400, this, &MainWindow::createRun);
    }
}

MainWindow::~MainWindow()
{
    stopStream();
}

void MainWindow::closeEvent(QCloseEvent *event)
{
    stopStream();
    QMainWindow::closeEvent(event);
}

void MainWindow::buildUi()
{
    auto *central = new QWidget(this);
    auto *rootLayout = new QVBoxLayout(central);
    rootLayout->setContentsMargins(18, 16, 18, 16);
    rootLayout->setSpacing(12);

    // Header
    auto *headerLayout = new QHBoxLayout();
    auto *titleBox = new QVBoxLayout();
    titleBox->setSpacing(1);
    auto *title = new QLabel(QStringLiteral("SodiumTrike Workbench"), central);
    title->setObjectName(QStringLiteral("appTitle"));
    auto *subtitle = new QLabel(QStringLiteral("Trae 风格多 Agent 工作台 · 自动派发 · 自动审核 · 汇总"), central);
    subtitle->setObjectName(QStringLiteral("appSubtitle"));
    titleBox->addWidget(title);
    titleBox->addWidget(subtitle);
    headerLayout->addLayout(titleBox);
    headerLayout->addStretch(1);
    m_apiLabel = new QLabel(QStringLiteral("API: %1").arg(m_apiBase), central);
    m_apiLabel->setObjectName(QStringLiteral("apiLabel"));
    m_apiLabel->setTextInteractionFlags(Qt::TextSelectableByMouse);
    headerLayout->addWidget(m_apiLabel);
    rootLayout->addLayout(headerLayout);

    auto *splitter = new QSplitter(Qt::Horizontal, central);
    splitter->setChildrenCollapsible(false);

    // ---------------- Left: run history ----------------
    auto *leftPanel = new QFrame(splitter);
    leftPanel->setObjectName(QStringLiteral("panel"));
    auto *leftLayout = new QVBoxLayout(leftPanel);
    leftLayout->setContentsMargins(14, 14, 14, 14);
    leftLayout->setSpacing(8);

    auto *runsHead = new QHBoxLayout();
    auto *runsTitle = new QLabel(QStringLiteral("运行记录"), leftPanel);
    runsTitle->setObjectName(QStringLiteral("panelTitle"));
    m_refreshButton = new QPushButton(QStringLiteral("刷新"), leftPanel);
    m_refreshButton->setObjectName(QStringLiteral("smallButton"));
    m_refreshButton->setCursor(Qt::PointingHandCursor);
    connect(m_refreshButton, &QPushButton::clicked, this, &MainWindow::refreshRuns);
    runsHead->addWidget(runsTitle);
    runsHead->addStretch(1);
    runsHead->addWidget(m_refreshButton);
    leftLayout->addLayout(runsHead);

    m_runsList = new QListWidget(leftPanel);
    m_runsList->setObjectName(QStringLiteral("runsList"));
    m_runsList->setWordWrap(true);
    connect(m_runsList, &QListWidget::currentItemChanged, this,
            [this](QListWidgetItem *current, QListWidgetItem *) {
                if (m_populatingRuns || current == nullptr) return;
                const QString runId = current->data(Qt::UserRole).toString();
                if (runId.isEmpty() || runId == m_currentRunId) return;
                loadRunSnapshot(runId, true);
            });
    leftLayout->addWidget(m_runsList, 1);

    auto *leftHint = new QLabel(QStringLiteral("点击一条运行记录，查看它的计划、子 Agent 时间线和审核结果。"), leftPanel);
    leftHint->setObjectName(QStringLiteral("hint"));
    leftHint->setWordWrap(true);
    leftLayout->addWidget(leftHint);

    // ---------------- Center: task + plan + summary ----------------
    auto *centerPanel = new QFrame(splitter);
    centerPanel->setObjectName(QStringLiteral("panel"));
    auto *centerLayout = new QVBoxLayout(centerPanel);
    centerLayout->setContentsMargins(16, 14, 16, 14);
    centerLayout->setSpacing(8);

    auto *taskTitle = new QLabel(QStringLiteral("主任务"), centerPanel);
    taskTitle->setObjectName(QStringLiteral("panelTitle"));
    centerLayout->addWidget(taskTitle);

    auto *projectRow = new QHBoxLayout();
    auto *projectLabel = new QLabel(QStringLiteral("项目"), centerPanel);
    projectLabel->setObjectName(QStringLiteral("hint"));
    m_projectEdit = new QLineEdit(QStringLiteral("SodiumTrike-Demo"), centerPanel);
    m_projectEdit->setObjectName(QStringLiteral("projectEdit"));
    m_projectEdit->setReadOnly(true);
    m_projectEdit->setMaximumWidth(220);
    projectRow->addWidget(projectLabel);
    projectRow->addWidget(m_projectEdit);
    projectRow->addStretch(1);
    centerLayout->addLayout(projectRow);

    m_taskEdit = new QPlainTextEdit(centerPanel);
    m_taskEdit->setObjectName(QStringLiteral("taskEdit"));
    m_taskEdit->setPlainText(QStringLiteral("请查询 SodiumTrike-Demo 的当前状态，生成给下一个子对话的交接摘要，并自动审核汇总。"));
    m_taskEdit->setFixedHeight(78);
    centerLayout->addWidget(m_taskEdit);

    auto *runRow = new QHBoxLayout();
    m_runButton = new QPushButton(QStringLiteral("开始运行"), centerPanel);
    m_runButton->setObjectName(QStringLiteral("primaryButton"));
    m_runButton->setCursor(Qt::PointingHandCursor);
    connect(m_runButton, &QPushButton::clicked, this, &MainWindow::createRun);
    m_statusLabel = new QLabel(QStringLiteral("就绪"), centerPanel);
    m_statusLabel->setObjectName(QStringLiteral("statusLabel"));
    m_statusLabel->setWordWrap(true);
    runRow->addWidget(m_runButton);
    runRow->addWidget(m_statusLabel, 1);
    centerLayout->addLayout(runRow);

    auto *planTitle = new QLabel(QStringLiteral("计划与子任务"), centerPanel);
    planTitle->setObjectName(QStringLiteral("sectionTitle"));
    centerLayout->addWidget(planTitle);

    m_planTable = new QTableWidget(0, 5, centerPanel);
    m_planTable->setHorizontalHeaderLabels(
        {QStringLiteral("任务"), QStringLiteral("标题"), QStringLiteral("Agent"),
         QStringLiteral("依赖"), QStringLiteral("状态")});
    m_planTable->setEditTriggers(QAbstractItemView::NoEditTriggers);
    m_planTable->setSelectionBehavior(QAbstractItemView::SelectRows);
    m_planTable->setSelectionMode(QAbstractItemView::SingleSelection);
    m_planTable->setFocusPolicy(Qt::NoFocus);
    m_planTable->verticalHeader()->setVisible(false);
    m_planTable->horizontalHeader()->setStretchLastSection(true);
    m_planTable->horizontalHeader()->setSectionResizeMode(0, QHeaderView::ResizeToContents);
    m_planTable->horizontalHeader()->setSectionResizeMode(1, QHeaderView::Stretch);
    m_planTable->horizontalHeader()->setSectionResizeMode(2, QHeaderView::ResizeToContents);
    m_planTable->horizontalHeader()->setSectionResizeMode(3, QHeaderView::ResizeToContents);
    m_planTable->horizontalHeader()->setSectionResizeMode(4, QHeaderView::ResizeToContents);
    m_planTable->setMinimumHeight(150);
    centerLayout->addWidget(m_planTable, 3);

    auto *summaryTitle = new QLabel(QStringLiteral("汇总结果"), centerPanel);
    summaryTitle->setObjectName(QStringLiteral("sectionTitle"));
    centerLayout->addWidget(summaryTitle);

    m_summaryView = new QTextBrowser(centerPanel);
    m_summaryView->setObjectName(QStringLiteral("summaryView"));
    m_summaryView->setPlaceholderText(QStringLiteral("运行完成后，这里显示 Aggregator 的汇总结果。"));
    m_summaryView->setMinimumHeight(110);
    centerLayout->addWidget(m_summaryView, 2);

    // ---------------- Right: agent timeline + reviews ----------------
    auto *rightPanel = new QFrame(splitter);
    rightPanel->setObjectName(QStringLiteral("panel"));
    auto *rightLayout = new QVBoxLayout(rightPanel);
    rightLayout->setContentsMargins(16, 14, 16, 14);
    rightLayout->setSpacing(8);

    auto *timelineTitle = new QLabel(QStringLiteral("子 Agent 时间线"), rightPanel);
    timelineTitle->setObjectName(QStringLiteral("panelTitle"));
    rightLayout->addWidget(timelineTitle);

    m_timelineTable = new QTableWidget(0, 3, rightPanel);
    m_timelineTable->setHorizontalHeaderLabels(
        {QStringLiteral("#"), QStringLiteral("事件"), QStringLiteral("详情")});
    m_timelineTable->setEditTriggers(QAbstractItemView::NoEditTriggers);
    m_timelineTable->setSelectionBehavior(QAbstractItemView::SelectRows);
    m_timelineTable->setSelectionMode(QAbstractItemView::SingleSelection);
    m_timelineTable->setFocusPolicy(Qt::NoFocus);
    m_timelineTable->setWordWrap(true);
    m_timelineTable->verticalHeader()->setVisible(false);
    m_timelineTable->horizontalHeader()->setStretchLastSection(true);
    m_timelineTable->horizontalHeader()->setSectionResizeMode(0, QHeaderView::ResizeToContents);
    m_timelineTable->horizontalHeader()->setSectionResizeMode(1, QHeaderView::ResizeToContents);
    m_timelineTable->horizontalHeader()->setSectionResizeMode(2, QHeaderView::Stretch);
    rightLayout->addWidget(m_timelineTable, 3);

    auto *reviewTitle = new QLabel(QStringLiteral("自动审核"), rightPanel);
    reviewTitle->setObjectName(QStringLiteral("sectionTitle"));
    rightLayout->addWidget(reviewTitle);

    m_reviewsView = new QTextBrowser(rightPanel);
    m_reviewsView->setObjectName(QStringLiteral("reviewsView"));
    m_reviewsView->setPlaceholderText(QStringLiteral("Reviewer 的 pass / revise / reject 结论会显示在这里。"));
    m_reviewsView->setMinimumHeight(150);
    rightLayout->addWidget(m_reviewsView, 2);

    splitter->addWidget(leftPanel);
    splitter->addWidget(centerPanel);
    splitter->addWidget(rightPanel);
    splitter->setStretchFactor(0, 0);
    splitter->setStretchFactor(1, 1);
    splitter->setStretchFactor(2, 1);
    splitter->setSizes({250, 560, 600});

    rootLayout->addWidget(splitter, 1);
    setCentralWidget(central);
}

void MainWindow::applyStyle()
{
    setStyleSheet(QStringLiteral(R"(
        QMainWindow, QWidget {
            background-color: #f6f4ee;
            color: #1c2430;
            font-size: 13px;
        }
        QFrame#panel {
            background-color: #ffffff;
            border: 1px solid rgba(28, 36, 48, 0.11);
            border-radius: 16px;
        }
        QLabel#appTitle { font-size: 22px; font-weight: 800; color: #1c2430; }
        QLabel#appSubtitle { color: #5b6673; font-size: 12px; }
        QLabel#apiLabel {
            color: #1757ac; background-color: #eaf3ff;
            border: 1px solid #b9d6fa; border-radius: 11px;
            padding: 6px 10px; font-size: 11px;
        }
        QLabel#panelTitle { font-size: 15px; font-weight: 800; color: #1c2430; }
        QLabel#sectionTitle { font-size: 12px; font-weight: 800; color: #5b6673; margin-top: 4px; }
        QLabel#hint { color: #7a8490; font-size: 11px; }
        QLabel#statusLabel { color: #5b6673; font-size: 12px; }
        QPushButton#primaryButton {
            background-color: #1b64be; color: white; border: none;
            border-radius: 16px; padding: 8px 18px; font-weight: 700;
        }
        QPushButton#primaryButton:hover { background-color: #1757ac; }
        QPushButton#primaryButton:disabled { background-color: #9bb9df; }
        QPushButton#smallButton {
            background-color: #ffffff; border: 1px solid rgba(28, 36, 48, 0.18);
            border-radius: 9px; padding: 4px 10px; color: #5b6673;
        }
        QPushButton#smallButton:hover { background-color: #fbfaf7; color: #1c2430; }
        QLineEdit#projectEdit, QPlainTextEdit#taskEdit {
            background-color: #fbfaf7; border: 1px solid rgba(28, 36, 48, 0.11);
            border-radius: 10px; padding: 7px 9px;
            selection-background-color: #cfe5ff;
        }
        QListWidget#runsList {
            background-color: #fbfaf7; border: 1px solid rgba(28, 36, 48, 0.11);
            border-radius: 12px; padding: 4px; outline: 0;
        }
        QListWidget#runsList::item { padding: 8px 7px; border-radius: 8px; margin: 2px 0; color: #1c2430; }
        QListWidget#runsList::item:selected { background-color: #eaf3ff; color: #1757ac; }
        QTableWidget {
            background-color: #ffffff; alternate-background-color: #fbfaf7;
            border: 1px solid rgba(28, 36, 48, 0.11); border-radius: 12px;
            gridline-color: transparent; outline: 0;
        }
        QHeaderView::section {
            background-color: #fbfaf7; color: #7a8490; border: none;
            border-bottom: 1px solid rgba(28, 36, 48, 0.11);
            padding: 6px 8px; font-size: 11px; font-weight: 700;
        }
        QTableWidget::item { padding: 5px 6px; border-bottom: 1px solid rgba(28, 36, 48, 0.06); }
        QTextBrowser#summaryView, QTextBrowser#reviewsView {
            background-color: #fbfaf7; border: 1px solid rgba(28, 36, 48, 0.11);
            border-radius: 12px; padding: 7px;
        }
        QSplitter::handle { background-color: transparent; width: 9px; }
        QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
        QScrollBar::handle:vertical { background: #d7d3c8; border-radius: 4px; min-height: 24px; }
    )"));
}

// ---------------------------------------------------------------------------
// Runs list
// ---------------------------------------------------------------------------

void MainWindow::refreshRuns()
{
    QNetworkRequest request(QUrl(m_apiBase + QStringLiteral("/api/runs?limit=50")));
    request.setRawHeader("Accept", "application/json");
    QNetworkReply *reply = m_network->get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply]() { onRunsLoaded(reply); });
}

void MainWindow::onRunsLoaded(QNetworkReply *reply)
{
    reply->deleteLater();
    if (reply->error() != QNetworkReply::NoError) {
        showError(QStringLiteral("加载运行记录失败：%1").arg(reply->errorString()));
        return;
    }
    bool ok = false;
    const QJsonObject root = parseJsonObject(reply, &ok);
    if (!ok || !root.value(QStringLiteral("ok")).toBool()) {
        showError(QStringLiteral("运行记录响应格式不正确。"));
        return;
    }

    const QString selectedId = m_currentRunId;
    m_populatingRuns = true;
    m_runsList->clear();
    const QJsonArray runs = root.value(QStringLiteral("runs")).toArray();
    for (const QJsonValue &value : runs) {
        const QJsonObject run = value.toObject();
        const QString runId = run.value(QStringLiteral("run_id")).toString();
        const QString text = QStringLiteral("%1 · %2\n%3 · %4 个事件")
            .arg(run.value(QStringLiteral("project_name")).toString(),
                 runStatusText(run.value(QStringLiteral("status")).toString()),
                 runId)
            .arg(run.value(QStringLiteral("last_seq")).toInt());
        auto *item = new QListWidgetItem(text);
        item->setData(Qt::UserRole, runId);
        item->setToolTip(run.value(QStringLiteral("task")).toString());
        m_runsList->addItem(item);
        if (!selectedId.isEmpty() && runId == selectedId) {
            m_runsList->setCurrentItem(item);
        }
    }
    if (m_runsList->count() == 0) {
        auto *empty = new QListWidgetItem(QStringLiteral("暂无运行记录"));
        empty->setFlags(empty->flags() & ~Qt::ItemIsSelectable);
        m_runsList->addItem(empty);
    }
    m_populatingRuns = false;
}

// ---------------------------------------------------------------------------
// Create run + snapshot + SSE
// ---------------------------------------------------------------------------

void MainWindow::createRun()
{
    const QString task = m_taskEdit->toPlainText().trimmed();
    if (task.isEmpty()) {
        showError(QStringLiteral("任务不能为空。"));
        return;
    }
    m_runButton->setEnabled(false);
    setStatus(QStringLiteral("正在创建运行…"), QStringLiteral("busy"));

    QJsonObject body;
    body.insert(QStringLiteral("project_name"), m_projectEdit->text().trimmed());
    body.insert(QStringLiteral("task"), task);

    QNetworkRequest request(QUrl(m_apiBase + QStringLiteral("/api/runs")));
    request.setHeader(QNetworkRequest::ContentTypeHeader, QStringLiteral("application/json"));
    QNetworkReply *reply = m_network->post(request, QJsonDocument(body).toJson(QJsonDocument::Compact));
    connect(reply, &QNetworkReply::finished, this, [this, reply]() { onRunCreated(reply); });
}

void MainWindow::onRunCreated(QNetworkReply *reply)
{
    m_runButton->setEnabled(true);
    reply->deleteLater();
    if (reply->error() != QNetworkReply::NoError) {
        showError(QStringLiteral("创建运行失败：%1").arg(reply->errorString()));
        quitAutoRun(1);
        return;
    }
    bool ok = false;
    const QJsonObject root = parseJsonObject(reply, &ok);
    const QString runId = root.value(QStringLiteral("run_id")).toString();
    if (!ok || !root.value(QStringLiteral("ok")).toBool() || runId.isEmpty()) {
        showError(QStringLiteral("创建运行响应格式不正确。"));
        quitAutoRun(1);
        return;
    }
    refreshRuns();
    loadRunSnapshot(runId, true);
}

void MainWindow::loadRunSnapshot(const QString &runId, bool openStream)
{
    stopStream();
    clearRunView();
    m_currentRunId = runId;
    setStatus(QStringLiteral("正在加载运行快照…"), QStringLiteral("busy"));

    QNetworkRequest request(QUrl(m_apiBase + QStringLiteral("/api/runs/") + runId));
    request.setRawHeader("Accept", "application/json");
    QNetworkReply *reply = m_network->get(request);
    connect(reply, &QNetworkReply::finished, this, [this, reply, runId, openStream]() {
        onSnapshotLoaded(reply, runId, openStream);
    });
}

void MainWindow::onSnapshotLoaded(QNetworkReply *reply, const QString &runId, bool openStream)
{
    reply->deleteLater();
    if (reply->error() != QNetworkReply::NoError) {
        showError(QStringLiteral("加载运行快照失败：%1").arg(reply->errorString()));
        quitAutoRun(1);
        return;
    }
    if (runId != m_currentRunId) return;

    bool ok = false;
    const QJsonObject root = parseJsonObject(reply, &ok);
    if (!ok) {
        showError(QStringLiteral("运行快照响应格式不正确。"));
        quitAutoRun(1);
        return;
    }

    const QJsonObject run = root.value(QStringLiteral("run")).toObject();
    const QJsonArray events = root.value(QStringLiteral("events")).toArray();
    for (const QJsonValue &value : events) {
        handleEvent(value.toObject());
    }

    const QString status = run.value(QStringLiteral("status")).toString();
    if (openStream && status == QStringLiteral("running")) {
        startStream(runId, m_lastSeq);
    } else if (status == QStringLiteral("completed")) {
        setStatus(QStringLiteral("已完成"), QStringLiteral("ok"));
        finishAutoRun();
    } else if (status == QStringLiteral("failed")) {
        setStatus(QStringLiteral("运行失败"), QStringLiteral("bad"));
    }
}

void MainWindow::startStream(const QString &runId, int afterSeq)
{
    stopStream();
    m_streamBuffer.clear();
    QNetworkRequest request(QUrl(QStringLiteral("%1/api/runs/%2/events?after=%3")
                                     .arg(m_apiBase, runId)
                                     .arg(afterSeq)));
    request.setRawHeader("Accept", "text/event-stream");
    request.setAttribute(QNetworkRequest::CacheLoadControlAttribute, QNetworkRequest::AlwaysNetwork);
    QNetworkReply *reply = m_network->get(request);
    m_streamReply = reply;
    setStatus(QStringLiteral("正在接收事件流…"), QStringLiteral("busy"));
    connect(reply, &QNetworkReply::readyRead, this, [this, reply]() {
        if (reply == m_streamReply) onStreamReadyRead(reply);
    });
    connect(reply, &QNetworkReply::finished, this, [this, reply]() { onStreamFinished(reply); });
}

void MainWindow::onStreamReadyRead(QNetworkReply *reply)
{
    m_streamBuffer.append(reply->readAll());
    consumeStreamBuffer();
}

void MainWindow::onStreamFinished(QNetworkReply *reply)
{
    if (reply != m_streamReply) {
        reply->deleteLater();
        return;
    }
    onStreamReadyRead(reply);
    m_streamReply = nullptr;
    const auto error = reply->error();
    if (error != QNetworkReply::NoError && error != QNetworkReply::OperationCanceledError) {
        showError(QStringLiteral("事件流中断：%1").arg(reply->errorString()));
        quitAutoRun(1);
    }
    reply->deleteLater();
}

void MainWindow::stopStream()
{
    if (!m_streamReply) return;
    QNetworkReply *reply = m_streamReply;
    m_streamReply = nullptr;
    reply->disconnect(this);
    reply->abort();
    reply->deleteLater();
}

void MainWindow::consumeStreamBuffer()
{
    m_streamBuffer.replace("\r\n", "\n");
    int separator = -1;
    while ((separator = m_streamBuffer.indexOf("\n\n")) >= 0) {
        const QByteArray block = m_streamBuffer.left(separator);
        m_streamBuffer.remove(0, separator + 2);

        QByteArray data;
        for (const QByteArray &line : block.split('\n')) {
            if (line.startsWith("data:")) {
                if (!data.isEmpty()) data.append('\n');
                data.append(line.mid(5).trimmed());
            }
        }
        if (data.isEmpty()) continue;
        QJsonParseError error{};
        const QJsonDocument document = QJsonDocument::fromJson(data, &error);
        if (error.error == QJsonParseError::NoError && document.isObject()) {
            handleEvent(document.object());
        }
    }
}

// ---------------------------------------------------------------------------
// Event handling
// ---------------------------------------------------------------------------

void MainWindow::handleEvent(const QJsonObject &event)
{
    const int seq = event.value(QStringLiteral("seq")).toInt();
    const QString type = event.value(QStringLiteral("type")).toString();
    const QJsonObject payload = event.value(QStringLiteral("payload")).toObject();
    m_lastSeq = qMax(m_lastSeq, seq);

    appendTimeline(event);

    if (type == QStringLiteral("run.started")) {
        setStatus(QStringLiteral("运行中：Supervisor 正在拆解任务…"), QStringLiteral("busy"));
    } else if (type == QStringLiteral("plan.created")) {
        renderPlan(payload);
        setStatus(QStringLiteral("计划已生成，自动派发子 Agent…"), QStringLiteral("busy"));
    } else if (type == QStringLiteral("agent.started")) {
        const int attempt = payload.value(QStringLiteral("attempt")).toInt();
        updatePlanStatus(payload.value(QStringLiteral("task_id")).toString(),
                         attempt > 1 ? QStringLiteral("修订中") : QStringLiteral("执行中"), attempt);
        setStatus(QStringLiteral("子 Agent 执行中：%1 · %2")
                      .arg(payload.value(QStringLiteral("agent")).toString(),
                           payload.value(QStringLiteral("task_id")).toString()),
                  QStringLiteral("busy"));
    } else if (type == QStringLiteral("agent.output")) {
        const int attempt = payload.value(QStringLiteral("attempt")).toInt();
        updatePlanStatus(payload.value(QStringLiteral("task_id")).toString(),
                         QStringLiteral("待审核"), attempt);
        setStatus(QStringLiteral("自动审核中…"), QStringLiteral("busy"));
    } else if (type == QStringLiteral("review.result")) {
        const QString decision = payload.value(QStringLiteral("decision")).toString();
        const QString taskId = payload.value(QStringLiteral("task_id")).toString();
        if (decision == QStringLiteral("pass")) {
            updatePlanStatus(taskId, QStringLiteral("已通过"));
            setStatus(QStringLiteral("自动审核通过：%1").arg(taskId), QStringLiteral("busy"));
        } else if (decision == QStringLiteral("revise")) {
            updatePlanStatus(taskId, QStringLiteral("需修订"));
            setStatus(QStringLiteral("自动审核退回修订：%1").arg(taskId), QStringLiteral("busy"));
        } else {
            updatePlanStatus(taskId, QStringLiteral("已驳回"));
            setStatus(QStringLiteral("自动审核驳回：%1").arg(taskId), QStringLiteral("bad"));
        }
        appendReview(payload);
    } else if (type == QStringLiteral("aggregation.completed")) {
        m_summaryView->setPlainText(payload.value(QStringLiteral("summary")).toString());
        setStatus(QStringLiteral("汇总完成，等待运行结束…"), QStringLiteral("busy"));
    } else if (type == QStringLiteral("run.completed")) {
        m_summaryView->setPlainText(payload.value(QStringLiteral("summary")).toString());
        setStatus(QStringLiteral("已完成：交接摘要与汇总已生成"), QStringLiteral("ok"));
        refreshRuns();
        finishAutoRun();
    } else if (type == QStringLiteral("run.failed")) {
        showError(QStringLiteral("运行失败：%1").arg(payload.value(QStringLiteral("error")).toString()));
        quitAutoRun(1);
    }
}

void MainWindow::renderPlan(const QJsonObject &payload)
{
    m_planTable->setRowCount(0);
    m_taskRows.clear();
    const QJsonArray tasks = payload.value(QStringLiteral("tasks")).toArray();
    for (const QJsonValue &value : tasks) {
        const QJsonObject task = value.toObject();
        const QString taskId = task.value(QStringLiteral("task_id")).toString();
        const int row = m_planTable->rowCount();
        m_planTable->insertRow(row);

        QStringList dependencies;
        for (const QJsonValue &dep : task.value(QStringLiteral("depends_on")).toArray()) {
            dependencies << dep.toString();
        }
        m_planTable->setItem(row, 0, readOnlyItem(taskId));
        m_planTable->setItem(row, 1, readOnlyItem(task.value(QStringLiteral("title")).toString()));
        m_planTable->setItem(row, 2, readOnlyItem(task.value(QStringLiteral("agent")).toString()));
        m_planTable->setItem(row, 3, readOnlyItem(dependencies.isEmpty() ? QStringLiteral("-") : dependencies.join(QStringLiteral(", "))));
        m_planTable->setItem(row, 4, readOnlyItem(QStringLiteral("待派发")));
        m_taskRows.insert(taskId, row);
    }
}

void MainWindow::updatePlanStatus(const QString &taskId, const QString &status, int attempt)
{
    int row = m_taskRows.value(taskId, -1);
    if (row < 0) {
        row = m_planTable->rowCount();
        m_planTable->insertRow(row);
        m_planTable->setItem(row, 0, readOnlyItem(taskId));
        m_planTable->setItem(row, 1, readOnlyItem(QStringLiteral("-")));
        m_planTable->setItem(row, 2, readOnlyItem(QStringLiteral("-")));
        m_planTable->setItem(row, 3, readOnlyItem(QStringLiteral("-")));
        m_planTable->setItem(row, 4, readOnlyItem(status));
        m_taskRows.insert(taskId, row);
    }
    QTableWidgetItem *item = m_planTable->item(row, 4);
    if (!item) {
        item = readOnlyItem(status);
        m_planTable->setItem(row, 4, item);
    }
    const QString label = attempt > 1 ? QStringLiteral("%1 #%2").arg(status).arg(attempt) : status;
    item->setText(label);
    if (status == QStringLiteral("已通过")) {
        item->setForeground(QBrush(QColor(QStringLiteral("#006c10"))));
        item->setBackground(QBrush(QColor(QStringLiteral("#e8f6ea"))));
    } else if (status == QStringLiteral("需修订") || status == QStringLiteral("已驳回")) {
        item->setForeground(QBrush(QColor(QStringLiteral("#7a4a00"))));
        item->setBackground(QBrush(QColor(QStringLiteral("#fff4df"))));
    } else if (status == QStringLiteral("执行中") || status == QStringLiteral("修订中")) {
        item->setForeground(QBrush(QColor(QStringLiteral("#1757ac"))));
        item->setBackground(QBrush(QColor(QStringLiteral("#eaf3ff"))));
    } else {
        item->setForeground(QBrush(QColor(QStringLiteral("#5b6673"))));
        item->setBackground(QBrush(QColor(QStringLiteral("#fbfaf7"))));
    }
}

void MainWindow::appendReview(const QJsonObject &payload)
{
    const QString decision = payload.value(QStringLiteral("decision")).toString();
    const QString taskId = payload.value(QStringLiteral("task_id")).toString().toHtmlEscaped();
    const QString reviewer = payload.value(QStringLiteral("reviewer")).toString().toHtmlEscaped();
    const double score = payload.value(QStringLiteral("score")).toDouble();

    QString color = QStringLiteral("#006c10");
    QString label = QStringLiteral("PASS");
    if (decision == QStringLiteral("revise")) {
        color = QStringLiteral("#7a4a00");
        label = QStringLiteral("REVISE");
    } else if (decision == QStringLiteral("reject")) {
        color = QStringLiteral("#9b1c1c");
        label = QStringLiteral("REJECT");
    }

    QString html = QStringLiteral("<p style=\"margin:0 0 7px 0;\"><b style=\"color:%1;\">%2</b> "
                                  "<b>%3</b> · score %4 · <span style=\"color:#7a8490;\">%5</span>")
                       .arg(color, label, taskId, QString::number(score, 'f', 2), reviewer);

    QStringList issues;
    for (const QJsonValue &value : payload.value(QStringLiteral("issues")).toArray()) {
        issues << value.toString();
    }
    if (!issues.isEmpty()) {
        html += QStringLiteral("<br><span style=\"color:#5b6673;\">问题：%1</span>")
                    .arg(issues.join(QStringLiteral("；")).toHtmlEscaped());
    }
    QStringList changes;
    for (const QJsonValue &value : payload.value(QStringLiteral("required_changes")).toArray()) {
        changes << value.toString();
    }
    if (!changes.isEmpty()) {
        html += QStringLiteral("<br><span style=\"color:%1;\">要求：%2</span>")
                    .arg(color, changes.join(QStringLiteral("；")).toHtmlEscaped());
    }
    html += QStringLiteral("</p>");
    m_reviewHtml += html;
    m_reviewsView->setHtml(m_reviewHtml);
}

void MainWindow::appendTimeline(const QJsonObject &event)
{
    const int seq = event.value(QStringLiteral("seq")).toInt();
    const QString type = event.value(QStringLiteral("type")).toString();
    const QJsonObject payload = event.value(QStringLiteral("payload")).toObject();
    const int row = m_timelineTable->rowCount();
    m_timelineTable->insertRow(row);

    const QString detail = eventDetail(type, payload);
    QTableWidgetItem *seqItem = readOnlyItem(QString::number(seq).rightJustified(2, QLatin1Char('0')));
    QTableWidgetItem *typeItem = readOnlyItem(type);
    QTableWidgetItem *detailItem = readOnlyItem(detail);
    detailItem->setToolTip(detail);

    QColor background(QStringLiteral("#ffffff"));
    QColor foreground(QStringLiteral("#1c2430"));
    if (type == QStringLiteral("run.started") || type == QStringLiteral("aggregation.completed")
        || type == QStringLiteral("run.completed")) {
        background = QColor(QStringLiteral("#eaf3ff"));
        foreground = QColor(QStringLiteral("#1757ac"));
    } else if (type == QStringLiteral("review.result")) {
        const QString decision = payload.value(QStringLiteral("decision")).toString();
        if (decision == QStringLiteral("pass")) {
            background = QColor(QStringLiteral("#e8f6ea"));
            foreground = QColor(QStringLiteral("#006c10"));
        } else if (decision == QStringLiteral("revise")) {
            background = QColor(QStringLiteral("#fff4df"));
            foreground = QColor(QStringLiteral("#7a4a00"));
        } else {
            background = QColor(QStringLiteral("#fff0f0"));
            foreground = QColor(QStringLiteral("#9b1c1c"));
        }
    } else if (type == QStringLiteral("run.failed")) {
        background = QColor(QStringLiteral("#fff0f0"));
        foreground = QColor(QStringLiteral("#9b1c1c"));
    }

    for (QTableWidgetItem *item : {seqItem, typeItem, detailItem}) {
        item->setBackground(QBrush(background));
        item->setForeground(QBrush(foreground));
    }
    m_timelineTable->setItem(row, 0, seqItem);
    m_timelineTable->setItem(row, 1, typeItem);
    m_timelineTable->setItem(row, 2, detailItem);
    m_timelineTable->resizeRowToContents(row);
    m_timelineTable->scrollToBottom();
}

QString MainWindow::eventDetail(const QString &type, const QJsonObject &payload) const
{
    if (type == QStringLiteral("run.started")) {
        return QStringLiteral("%1 · %2")
            .arg(payload.value(QStringLiteral("project_name")).toString(),
                 payload.value(QStringLiteral("task")).toString());
    }
    if (type == QStringLiteral("plan.created")) {
        QStringList parts;
        const QJsonArray tasks = payload.value(QStringLiteral("tasks")).toArray();
        for (const QJsonValue &value : tasks) {
            const QJsonObject task = value.toObject();
            parts << QStringLiteral("%1→%2").arg(task.value(QStringLiteral("task_id")).toString(),
                                                    task.value(QStringLiteral("agent")).toString());
        }
        return QStringLiteral("拆解 %1 个子任务：%2").arg(tasks.size()).arg(parts.join(QStringLiteral(", ")));
    }
    if (type == QStringLiteral("agent.started")) {
        const QString note = payload.value(QStringLiteral("note")).toString();
        QString text = QStringLiteral("%1 · %2 · attempt %3")
                           .arg(payload.value(QStringLiteral("task_id")).toString(),
                                payload.value(QStringLiteral("agent")).toString())
                           .arg(payload.value(QStringLiteral("attempt")).toInt());
        if (!note.isEmpty()) text += QStringLiteral(" · ") + note;
        return text;
    }
    if (type == QStringLiteral("agent.output")) {
        return QStringLiteral("%1 · %2：%3")
            .arg(payload.value(QStringLiteral("task_id")).toString(),
                 payload.value(QStringLiteral("agent")).toString(),
                 payload.value(QStringLiteral("summary")).toString());
    }
    if (type == QStringLiteral("review.result")) {
        QString text = QStringLiteral("%1 · %2 · score %3")
                           .arg(payload.value(QStringLiteral("task_id")).toString(),
                                payload.value(QStringLiteral("decision")).toString(),
                                QString::number(payload.value(QStringLiteral("score")).toDouble(), 'f', 2));
        QStringList changes;
        for (const QJsonValue &value : payload.value(QStringLiteral("required_changes")).toArray()) {
            changes << value.toString();
        }
        if (!changes.isEmpty()) text += QStringLiteral(" · 要求：") + changes.join(QStringLiteral("；"));
        return text;
    }
    if (type == QStringLiteral("aggregation.completed") || type == QStringLiteral("run.completed")) {
        return payload.value(QStringLiteral("summary")).toString();
    }
    if (type == QStringLiteral("run.failed")) {
        return payload.value(QStringLiteral("error")).toString();
    }
    return QString();
}

void MainWindow::clearRunView()
{
    m_streamBuffer.clear();
    m_lastSeq = 0;
    m_reviewHtml.clear();
    m_taskRows.clear();
    m_planTable->setRowCount(0);
    m_timelineTable->setRowCount(0);
    m_reviewsView->clear();
    m_summaryView->clear();
}

void MainWindow::setStatus(const QString &text, const QString &state)
{
    m_statusLabel->setText(text);
    if (state == QStringLiteral("busy")) {
        m_statusLabel->setStyleSheet(QStringLiteral("color:#1757ac; font-weight:600;"));
    } else if (state == QStringLiteral("ok")) {
        m_statusLabel->setStyleSheet(QStringLiteral("color:#006c10; font-weight:600;"));
    } else if (state == QStringLiteral("bad")) {
        m_statusLabel->setStyleSheet(QStringLiteral("color:#9b1c1c; font-weight:600;"));
    } else {
        m_statusLabel->setStyleSheet(QStringLiteral("color:#5b6673;"));
    }
}

void MainWindow::showError(const QString &message)
{
    qWarning().noquote() << message;
    setStatus(message, QStringLiteral("bad"));
}

void MainWindow::finishAutoRun()
{
    if (!m_autoRun || m_autoRunFinished) return;
    m_autoRunFinished = true;
    if (!m_screenshotPath.isEmpty()) {
        const QString absolute = QFileInfo(m_screenshotPath).absoluteFilePath();
        QDir().mkpath(QFileInfo(absolute).absolutePath());
        QTimer::singleShot(600, this, [this, absolute]() {
            const bool saved = grab().save(absolute);
            if (!saved) qWarning().noquote() << QStringLiteral("截图保存失败：") << absolute;
            QCoreApplication::quit();
        });
    } else {
        QTimer::singleShot(300, qApp, &QCoreApplication::quit);
    }
}

void MainWindow::quitAutoRun(int code)
{
    if (!m_autoRun || m_autoRunFinished) return;
    m_autoRunFinished = true;
    QTimer::singleShot(120, qApp, [code]() { QCoreApplication::exit(code); });
}
