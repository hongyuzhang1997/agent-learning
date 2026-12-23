#include <QApplication>
#include <QLabel>
#include <QNetworkAccessManager>
#include <QTimer>

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);

    // Touch the Network module too; the workbench client will use it for REST/SSE.
    QNetworkAccessManager manager;
    Q_UNUSED(manager);

    QLabel label(QStringLiteral("Qt 6 + MSVC + Qt Network: environment OK"));
    label.setAlignment(Qt::AlignCenter);
    label.resize(420, 100);
    label.show();

    // Small smoke test: quit automatically after 150 ms.
    QTimer::singleShot(150, &app, &QCoreApplication::quit);
    return app.exec();
}
