/// **********************************************************************
/// @file gev_realtime.h
/// Copyright (c) 2022 Teledyne DALSA Inc.
///
/// Description:
/// Contains function declarations related to rtkit client code to
/// communicate with rtkit-daemon via d-bus and some helpers.
///
///
/// Note:
///
///
///
/// **********************************************************************

#ifndef GEV_REALTIME_GEV_REALTIME_H
#define GEV_REALTIME_GEV_REALTIME_H

#include <stdint.h>      ///< for uint64_t, uint32_t etc.
#include <sys/syscall.h> ///< for syscall
#include <sys/types.h>   ///< for pid_t

#ifndef MAX_RT_PRIO
#define MAX_RT_PRIO 100 ///< defined in sched/prio.h
#endif

// rtkit client methods

int64_t RtkitGetRtTimeUSecMax();

int32_t RtkitGetMaxRealtimePriority();

int32_t RtkitGetMinNiceLevel();

int RtkitMakeThreadRealtime(pid_t tid, int priority);

int RtkitMakeThreadHighPriority(int nice);

// =========

// helpers

int SetRlimitRttime(uint64_t rttime_max);

pid_t GetThreadID();

int GetSchedRealtimePriority(pid_t pid);

int GetSchedRealtimePolicy(pid_t pid);

int MakeThreadRealtime(int priority);

// ========

#endif
