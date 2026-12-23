#pragma once

#include <QByteArray>
#include <QHash>
#include <QMainWindow>
#include <QString>

class QCloseEvent;
class QJsonObject;
class QLabel;
class QLineEdit;
class QListWidget;
class QListWidgetItem;
class QNetworkAccessManager;
class QNetworkReply;
class QPlainTextEdit;
class QPushButton;
class QTableWidget;
class QTextBrowser;

class MainWindow : public QMainWindow
{
    Q_OBJECT

public:
    explicit MainWindow(const QString &apiBase,
                        bool autoRun = false,
                        const QString &screenshotPath = QString(),
                        QWidget *parent = nullptr);
    ~MainWindow() override;

protected:
    void closeEvent(QCloseEvent *event) override;

private:
    void buildUi();
    void applyStyle();

    // Network: runs list, create run, snapshot, SSE stream
    void refreshRuns();
    void onRunsLoaded(QNetworkReply *reply);
    void createRun();
    void onRunCreated(QNetworkReply *reply);
    void loadRunSnapshot(const QString &runId, bool openStream);
    void onSnapshotLoaded(QNetworkReply *reply, const QString &runId, bool openStream);
    void startStream(const QString &runId, int afterSeq);
    void onStreamReadyRead(QNetworkReply *reply);
    void onStreamFinished(QNetworkReply *reply);
    void stopStream();
    void consumeStreamBuffer();

    // Event rendering
    void handleEvent(const QJsonObject &event);
    void renderPlan(const QJsonObject &payload);
    void updatePlanStatus(const QString &taskId, const QString &status, int attempt = 0);
    void appendReview(const QJsonObject &payload);
    void appendTimeline(const QJsonObject &event);
    QString eventDetail(const QString &type, const QJsonObject &payload) const;

    void clearRunView();
    void setStatus(const QString &text, const QString &state = QString());
    void showError(const QString &message);
    void finishAutoRun();
    void quitAutoRun(int code);

    QString m_apiBase;
    bool m_autoRun = false;
    QString m_screenshotPath;
    bool m_autoRunFinished = false;

    QListWidget *m_runsList = nullptr;
    QPushButton *m_refreshButton = nullptr;
    QLineEdit *m_projectEdit = nullptr;
    QPlainTextEdit *m_taskEdit = nullptr;
    QPushButton *m_runButton = nullptr;
    QLabel *m_statusLabel = nullptr;
    QLabel *m_apiLabel = nullptr;
    QTableWidget *m_planTable = nullptr;
    QTableWidget *m_timelineTable = nullptr;
    QTextBrowser *m_reviewsView = nullptr;
    QTextBrowser *m_summaryView = nullptr;

    QNetworkAccessManager *m_network = nullptr;
    QNetworkReply *m_streamReply = nullptr;
    QByteArray m_streamBuffer;
    QString m_currentRunId;
    int m_lastSeq = 0;
    QString m_reviewHtml;
    QHash<QString, int> m_taskRows;
    bool m_populatingRuns = false;
};
