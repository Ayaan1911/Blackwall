#pragma once
#include <stddef.h>
#include <stdint.h>

// Fixed limits for the first owned-AP observation experiment.
constexpr uint8_t kSpectreWindows = 3;
constexpr uint32_t kSpectreDwellMs = 120;
constexpr uint32_t kSpectrePeriodMs = 2000;
constexpr uint32_t kSpectreTimeoutMs = 1000;

void spectreSetup();
void spectrePoll(uint32_t now);
void spectreInput(char input);
void spectreSummary(char *out, size_t capacity);
void spectreDisplayLines(char (&lines)[4][22]);
