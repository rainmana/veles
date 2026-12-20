// Exercise the real Qt widgets and GLSL, including empty selections.
#include <QSettings>
#include <QSurfaceFormat>
#include <QTemporaryDir>
#include <gtest/gtest.h>

#include "ui/velesapplication.h"
#include "util/sampling/fake_sampler.h"
#include "util/settings/visualization.h"
#include "visualization/digram.h"
#include "visualization/trigram.h"

namespace {
using veles::util::FakeSampler;
using veles::visualization::DigramWidget;
using veles::visualization::TrigramWidget;

// Count lit pixels without depending on a specific driver or antialiasing.
int litPixels(QOpenGLWidget& widget) {
  const QImage frame = widget.grabFramebuffer();
  EXPECT_TRUE(widget.isValid());
  EXPECT_TRUE(widget.isVisible());
  EXPECT_FALSE(frame.isNull());
  int count = 0;
  for (int y = 0; y < frame.height(); ++y) {
    for (int x = 0; x < frame.width(); ++x) {
      if (frame.pixel(x, y) & 0xffffff) ++count;
    }
  }
  return count;
}

TEST(Visualization, SampleBoundaries) {
  const QByteArray empty, one("a"), two("ab"), three("abc");
  QByteArray ramp;
  for (int i = 0; i < 256; ++i) ramp.append(static_cast<char>(i));
  FakeSampler zero(empty), single(one), pair(two), triple(three), data(ramp);

  DigramWidget digram;
  digram.resize(256, 256);
  digram.setSampler(&zero);
  digram.show();
  EXPECT_EQ(litPixels(digram), 0);
  digram.setSampler(&single);
  EXPECT_EQ(litPixels(digram), 0);
  digram.setSampler(&pair);
  EXPECT_GT(litPixels(digram), 0);
  digram.setSampler(&data);
  EXPECT_GT(litPixels(digram), 100);

  veles::util::settings::visualization::setShowCaptions(false);
  TrigramWidget trigram;
  trigram.resize(512, 512);
  trigram.setSampler(&zero);
  trigram.show();
  EXPECT_EQ(litPixels(trigram), 0);
  trigram.setSampler(&pair);
  EXPECT_EQ(litPixels(trigram), 0);
  trigram.setSampler(&triple);
  const int axes_and_one_point = litPixels(trigram);
  EXPECT_GT(axes_and_one_point, 0);
  trigram.setSampler(&data);
  EXPECT_GT(litPixels(trigram), axes_and_one_point);
  trigram.setMode(TrigramWidget::EVisualizationMode::LAYERED_DIGRAM, false);
  EXPECT_GT(litPixels(trigram), axes_and_one_point);
}
}  // namespace

int main(int argc, char** argv) {
  ::testing::InitGoogleTest(&argc, argv);
  QSurfaceFormat format;
  format.setDepthBufferSize(24);
  format.setVersion(3, 3);
  format.setProfile(QSurfaceFormat::CoreProfile);
  QSurfaceFormat::setDefaultFormat(format);
  QApplication::setAttribute(Qt::AA_ShareOpenGLContexts);
  veles::ui::VelesApplication app(argc, argv);
  QTemporaryDir settings;
  if (!settings.isValid()) return 1;
  app.setOrganizationName("VelesTests");
  QSettings::setDefaultFormat(QSettings::IniFormat);
  QSettings::setPath(QSettings::IniFormat, QSettings::UserScope, settings.path());
  return RUN_ALL_TESTS();
}
