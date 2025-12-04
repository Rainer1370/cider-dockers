                GigE-V Framework for Linux
Notes on using real-time scheduling to acheive better performance
--------------------------------------------------------------------

For best success, the following tuning steps should be considered.

1) Use the Linux Capabilities interface
   The example programs have this deomstrated in their makefiles.
   After building an exampe program ... do,

      " sudo make rtcap"
 
   To enable CAP_SYS_NICE, CAP_SYS_RESOURCE, and CAP_NET_RAW for the program.

2) For NVIDIA Jetson platforms, use the Power Mode with the most CPUs enabled.
      Usually this is via /usr/sbin/nvpmodel or the GUI based Power Mode control.

      "sudo nvpmodel -m 0"   - will enable full power to the module.

      Remember to wake up all "idle" cpus 
      (Cpus that are enabled but in a low power idle state).

         "sudo jetson_clocks"     (depending on the platform, the cooling fan may start)

3) Disable Real-time limits on runtime scheduling usage. If not running a real-time 
   kernel, there is a limit on the ability to set real-time priorities for threads.

   The following 3 methods can disable throttling of real-time threads.
   
   i)  As a single command that can go in a script:
         sudo sh -c "/usr/bin/echo -1 > /proc/sys/kernel/sched_rt_runtime_us"
   
   ii) Alternately, as the "root" user: 
         "echo -1 > /proc/sys/kernel/sched_rt_runtime_us"
   
   iii) Or also as follows:
         " sudo -i "
         " echo -1 > /proc/sys/kernel/sched_rt_runtime_us"
         " exit "

4) Use the "chrt" command to run programs with altered scheduling.
         " sudo chrt -r 50 gst-launch-1.0 tdgigevsrc ! queue ! videoconvert ! ximagesink -e"
   will run the gstreamer pipeline with the tdgigevsrc plugin with SCHED_RR and a real-time
   priority of 50.





