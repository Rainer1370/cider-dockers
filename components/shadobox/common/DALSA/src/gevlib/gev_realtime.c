/***************************************************************** 
Copyright (c) 2022, Teledyne DALSA Inc.
All rights reserved.
Redistribution and use in source and binary forms, with or without 
modification, are permitted provided that the following conditions 
are met:
	-Redistributions of source code must retain the above copyright 
	notice, this list of conditions and the following disclaimer. 
	-Redistributions in binary form must reproduce the above 
	copyright notice, this list of conditions and the following 
	disclaimer in the documentation and/or other materials provided 
	with the distribution. 
	-Neither the name of DALSA Coreco nor the names of its 
	contributors may be used to endorse or promote products derived 
	from this software without specific prior written permission. 

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS 
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT 
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS 
FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE 
COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, 
INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES 
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR 
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) 
HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, 
STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) 
ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED 
OF THE POSSIBILITY OF SUCH DAMAGE.
*******************************************************************/
/// **********************************************************************
/// @file gev_realtime.c
/// Copyright (c) 2022 Teledyne DALSA Inc.
///
/// Description:
/// This file includes rtkit client code to communicate with
/// rtkit-daemon via d-bus and some helpers.
///
/// Note:
/// The main purpose of this file is to get the thread a realtime prioirty
/// through rtkit service.
///
///
/// **********************************************************************

#define G_LOG_USED_STRUCTURED       ///< Use structured log in glib
#define G_LOG_DOMAIN "gev_realtime" ///< Define the log domain of this library

#include "gev_realtime.h"

#include <gio/gio.h>      // for gdbus
#include <sys/resource.h> // for struct rlimit

/// # Define NO_GEV_API to use this library outside of GevAPI
/// - To define the symbol during compiling, add `-DNO_GEV_API` for gcc
#if !defined(NO_GEV_API)
#include "gevapi.h" // For LogPrint()
#endif

#define RTKIT_PROP_RT_TIME_U_SEC_MAX 0     ///< "RTTimeUSecMax"
#define RTKIT_PROP_MAX_REALTIME_PRIORITY 1 ///< "MaxRealtimePriority"
#define RTKIT_PROP_MIN_NICE_LEVEL 2        ///< "MinNiceLevel"

/// The rtkit property list
/// According to the definition in org.freedesktop.RealtimeKit1.xml
/// The "x", "i" are GVariant format strings.
/// Character Equivalent C type
/// - i	   gint32
/// - x	   gint64
#define RTKIT_PROP_LIST                                                        \
   {                                                                           \
      {"RTTimeUSecMax", "x"}, {"MaxRealtimePriority", "i"},                    \
      {                                                                        \
         "MinNiceLevel", "i"                                                   \
      }                                                                        \
   }

#define RTKIT_REVERSE_URL "org.freedesktop.RealtimeKit1" ///< rtkit reverse url
#define RTKIT_REVERSE_PATH                                                     \
   "/org/freedesktop/RealtimeKit1" ///< rtkit reverse path

#define RLIMIT_RTTIME_SOFT_HARD_RATIO                                          \
   0.9 ///<  RLIMIT_RTTIME soft limit hard limit ratio, range [0,1]

/// # About log messages
/// 1. Execute program with environment variable G_MESSAGES_DEBUG set to show
/// the g_debug messages. E.g. `G_MESSAGES_DEBUG=all` will show all messages,
/// `G_MESSAGES_DEBUG=gev_realtime` will show the messages only from this
/// library.
/// 2. Set with `GevSetLibraryConfigOptions(&options)`, where `options.logLevel
/// = GEV_LOG_LEVEL_DEBUG` to show the logs in GevAPI log method.
#define _Debug(format, ...)                                                    \
   do                                                                          \
   {                                                                           \
      g_debug("%s:%d %s() " format, __FILE__, __LINE__, __func__,              \
              ##__VA_ARGS__);                                                  \
      LogPrint(GEV_LOG_DEBUG, format "\n", ##__VA_ARGS__);                     \
   } while (0)

#if defined(NO_GEV_API)
#define LogPrint(...) ((void)0)
#endif

/// @struct RTKIT_PROP
/// rtkit-daemon property
typedef struct
{
   char* name;   ///< @brief rtkit-daemon property name: RTTimeUSecMax,
                 ///  MaxRealtimePriority or MinNiceLevel
   char* format; ///< GVariant format string, e.g. "x","i" etc.
} RTKIT_PROP;

/// @brief Make method call through gdbus to rtkit-daemon
/// @param [in] inParam The input parameter of the method
/// @param [out] outPtr The output result of the method
/// @param [in] method_name The name of the method
/// @param [in] interface_name The interface name
/// @return 0:success; -1:failure.
static int _RtkitCall(GVariant* inParam,
              GVariant** outPtr,
              char* method_name,
              char* interface_name)
{
   GDBusConnection* connection = NULL;
   GDBusProxy* proxy = NULL;
   GError* error = NULL;
   GVariant* parm = inParam;
   GVariant* result = NULL;

   connection = g_bus_get_sync(G_BUS_TYPE_SYSTEM, NULL, &error);
   if (error)
   {
      _Debug("System call failed.");
   }

   proxy = g_dbus_proxy_new_sync(connection, G_DBUS_PROXY_FLAGS_NONE,
                                 NULL,               /* GDBusInterfaceInfo* */
                                 RTKIT_REVERSE_URL,  /* name */
                                 RTKIT_REVERSE_PATH, /* object path */
                                 interface_name,     /* interface name */
                                 NULL,               /* GCancellable */
                                 &error);
   if (error)
   {
      _Debug("System call failed.");
   }

   result = g_dbus_proxy_call_sync(proxy, method_name, parm,
                                   G_DBUS_CALL_FLAGS_NONE, -1, NULL, &error);

   if (error)
   {
      _Debug("System call failed.");
   }

   g_object_unref(connection);
   g_object_unref(proxy);

   int ret = 0;
   if (error == NULL)
   {
      GVariant* temp = g_variant_new("v", result);
      g_variant_get(temp, "v", outPtr);
   }
   else
   {
      ret = -1;
   }

   return ret;
}

/// @brief Get a property from rtkit-daemon
/// @param [out] out The returned property value
/// @param [in] prop The property name
static void _RtkitGet(void* out, int prop)
{

   const RTKIT_PROP propList[] = RTKIT_PROP_LIST;
   RTKIT_PROP rtkitProp = propList[prop];

   GVariant* inParam = NULL;
   GVariant* outParam = NULL;

   // Prepare the input of the method
   // (ss) means a tuple, first element is string, second element is string.
   inParam = g_variant_new("(ss)", RTKIT_REVERSE_URL, rtkitProp.name);

   // Make the method call through GDbus
   _RtkitCall(inParam, &outParam, "Get", "org.freedesktop.DBus.Properties");

   // Unbox the output of the method
   // (v) means a tuple, element is GVariant.
   g_variant_get(outParam, "(v)", &outParam);
   g_variant_get(outParam, rtkitProp.format, out);
}

/// @brief get RTTimeUSecMax from rtkit-daemon,
/// @return RTTimeUSecMax
/// @note range  default value 200000
///        RLIMIT_RTTIME Specifies a limit (in microseconds) on the amount of
///        CPU time that a process scheduled under a real-time scheduling policy
///        may consume without making a blocking system call. Only the process
///        with the RLIMIT_RTTIME set and smaller than RTTimeUSecMax will be
///        approved by rtkit.
static int64_t _RtkitGetRtTimeUSecMax()
{
   int64_t ret = 0;
   _RtkitGet(&ret, RTKIT_PROP_RT_TIME_U_SEC_MAX);
   return ret;
}

/// @brief get MaxRealtimePriority from rtkit-daemon
/// @return MaxRealtimePriority
/// @note range [1,MAX_RT_PRIO-1] where MAX_RT_PRIO = 100 default value 20
static int32_t _RtkitGetMaxRealtimePriority()
{
   int32_t ret = 0;
   _RtkitGet(&ret, RTKIT_PROP_MAX_REALTIME_PRIORITY);
   return ret;
}

/// @brief get MinNiceLevel from rtkit-daemon, default value -15
/// @return MinNiceLevel
/// @note   The range of the nice value is +19 (low priority) to -20 (high
///        priority).
static int32_t _RtkitGetMinNiceLevel()
{
   int32_t ret = 0;
   _RtkitGet(&ret, RTKIT_PROP_MIN_NICE_LEVEL);
   return ret;
}

/// @brief Make thread realtime and set realtime priority
/// @param [in] tid thread id, should get from GetThreadID() (a syscall
/// wrapper),
///            not the pthread_self() value
/// @param [in] priority realtime priority, range [1, MaxRealtimePriority]
/// @return The error from RtkitCall(). 0:success, -1: failure.
static int _RtkitMakeThreadRealtime(pid_t tid, int priority)
{
   GVariant* inParam = NULL;
   GVariant* outParam = NULL;
   int error = 0;
   // (tu) means a tuple, fist element is guint64, second element is guint32.
   inParam = g_variant_new("(tu)", tid, priority);

   error =
       _RtkitCall(inParam, &outParam, "MakeThreadRealtime", RTKIT_REVERSE_URL);

   return error;
}

/// @brief Make thread nice value
/// @param [in] nice nice priority value, range [MinNiceLevel, 20]
/// @return The error from RtkitCall(). 0:success, -1: failure.
static int _RtkitMakeThreadHighPriority(int nice)
{
   GVariant* inParam = NULL;
   GVariant* outParam = NULL;
   int error = 0;
   // (ti) means a tuple, fist element is guint64, second element is gint32.
   inParam = g_variant_new("(ti)", 0, nice);

   error = _RtkitCall(inParam, &outParam, "MakeThreadHighPriority",
                     RTKIT_REVERSE_URL);

   return error;
}

/// @brief Set RLIMIT_RTTIME value of the process.
/// @param [in] rttime_max RLIMIT_RTTIME
/// @return 0: success; other values: errno.
/// @note  RLIMIT_RTTIME Specifies a limit (in microseconds) on the amount of
///        CPU time that a process scheduled under a real-time scheduling policy
///        may consume without making a blocking system call. Only the process
///        with the RLIMIT_RTTIME set and smaller than RTTimeUSecMax will be
///        approved by rtkit.
static int _SetRlimitRttime(uint64_t rttime_max)
{
   struct rlimit rtLimit = {0, 0};
   // soft
   rtLimit.rlim_cur =
       (uint64_t)((double)rttime_max * RLIMIT_RTTIME_SOFT_HARD_RATIO);
   // hard
   rtLimit.rlim_max = rttime_max;
   int error = setrlimit(RLIMIT_RTTIME, &rtLimit);
   int ret = 0;
   if (error != 0)
   {
      ret = errno;
   }
   return ret;
}

/// @brief Get thread id, a syscall wrapper. Nothing to do with POSIX thread id
/// (not a pthread_t).
/// @return thread id
/// @note  In a single-threaded process, the thread ID is equal to the process
/// ID (PID,as returned by getpid(2)).
static pid_t _gettid(void)
{
   #ifndef gettid
      return (pid_t) syscall(SYS_gettid);
   #else
      return gettid();
   #endif
}
pid_t GetThreadID(void) { return _gettid(); }

/// @brief Get a process's current realtime priority. This is a sched_getparam
/// wrapper.
/// @param [in] pid process id or thread id
/// @return realtime priority
static int _GetSchedRealtimePriority(pid_t pid)
{
   struct sched_param param;
   memset(&param, 0, sizeof(param));
   int error = 0;
   error = sched_getparam(pid, &param);
   if (error)
   {
      _Debug("System call failed.");
   }
   return param.sched_priority;
}

/// @brief Get a process's current realtime policy. This is a sched_getscheduler
/// wrapper.
/// @param [in] pid process id or thread id
/// @return policy numeric value.
/// @note  The values are defined in sched.h as:
///        - SCHED_OTHER		0
///        - SCHED_FIFO		1
///        - SCHED_RR		2
///        - SCHED_RESET_ON_FORK	0x40000000
static int _GetSchedRealtimePolicy(pid_t pid)
{
   int policy = 0;
   policy = sched_getscheduler(pid);
   return policy;
}

/// @brief Make current thread realtime. A wrapper of RtkitMakeThreadRealtime,
/// easy to use and test included.
/// @param [in] priority [1,MAX_RT_PRIO-1] where MAX_RT_PRIO = 100
/// @return 0 success, other error.
int MakeThreadRealtime(int priority)
{

   // g_log_set_writer_func (g_log_writer_standard_streams, NULL, NULL);
   // g_log_set_writer_func (g_log_writer_journald, NULL, NULL);

   // Get the current thread's tid
   int error;
   
   int tid = GetThreadID();

   if (priority < 1 || priority > MAX_RT_PRIO - 1)
   {
      g_warning("priority value range is [1,99], given %d", priority);
      return -1;
   }

   // Do the preparation:
   // - Get the RTTimeUSecMax from rtkit-daemon
   // - Set the RLIMIT_RTTIME to the process
   // It's a time in microsec
   uint64_t aRtTimeUSecMax = (uint64_t)_RtkitGetRtTimeUSecMax();
   error = _SetRlimitRttime(aRtTimeUSecMax);
   if (error)
   {
      _Debug("System call failed.");
   }

   // Make realtime
   // - Get the MaxRealtimePriority (max-realtime-priority) from rtkit-daemon
   // - Call rtkit-daemon's MakeThreadRealtime
   int32_t aMaxRtPrio = _RtkitGetMaxRealtimePriority();
   if (priority > aMaxRtPrio)
   {
	   priority = aMaxRtPrio-1;
      _Debug("priority = %d, aMaxRtPrio= %d", priority, aMaxRtPrio);
   }
   error = _RtkitMakeThreadRealtime(tid, priority);
   if (error)
   {
      _Debug("System call failed.");
   }

   // Test
   // If the true value doesn't equal to the setting value, give warning.
   //  - Situation 1: Completed failed to make realtime
   int truePriority = _GetSchedRealtimePriority(tid);
   _Debug("tid = %d: True Priority = %d, Default Max Prioirty = %d, "
          "Expected Priority = %d",
          tid, truePriority, aMaxRtPrio, priority);
   int policy = _GetSchedRealtimePolicy(tid);
   if (policy == SCHED_OTHER)
   {
      _Debug("Get realtime priority failed.");
   }

   return 0;
}
