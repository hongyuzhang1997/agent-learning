#include "mainwindow.h"

#include <QApplication>
#include <QCommandLineOption>
#include <QCommandLineParser>
#include <QFileInfo>
#include <QFont>
#include <QFontDatabase>

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("SodiumTrikeWorkbench"));
    app.setOrganizationName(QStringLiteral("AgentLearning"));
    app.setStyle(QStringLiteral("Fusion"));

    QString fontFamily = QStringLiteral("Microsoft YaHei UI");
    const QString fontFile = QStringLiteral("C:/Windows/Fonts/msyh.ttc");
    if (QFileInfo::exists(fontFile)) {
        const int fontId = QFontDatabase::addApplicationFont(fontFile);
        if (fontId >= 0) {
            const QStringList families = QFontDatabase::applicationFontFamilies(fontId);
            if (!families.isEmpty()) fontFamily = families.first();
        }
    }
    QFont font(fontFamily);
    font.setPointSize(9);
    app.setFont(font);

    QCommandLineParser parser;
    parser.setApplicationDescription(QStringLiteral("SodiumTrike Multi-Agent Workbench (Qt/C++ client)"));
    parser.addHelpOption();

    const QString defaultApi = qEnvironmentVariable("WORKBENCH_API_BASE", QStringLiteral("http://127.0.0.1:8787"));
    QCommandLineOption apiOption(
        QStringList{QStringLiteral("api-base")},
        QStringLiteral("Backend API base URL."),
        QStringLiteral("url"),
        defaultApi);
    QCommandLineOption autoRunOption(
        QStringList{QStringLiteral("auto-run")},
        QStringLiteral("Create one run on startup (smoke test)."));
    QCommandLineOption screenshotOption(
        QStringList{QStringLiteral("screenshot")},
        QStringLiteral("Save a screenshot after --auto-run finishes."),
        QStringLiteral("path"));
    parser.addOption(apiOption);
    parser.addOption(autoRunOption);
    parser.addOption(screenshotOption);
    parser.process(app);

    MainWindow window(parser.value(apiOption), parser.isSet(autoRunOption), parser.value(screenshotOption));
    window.show();
    return app.exec();
}
