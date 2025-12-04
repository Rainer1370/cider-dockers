xspress3 config 1 1024*16 0 debug baseIP '10.0.1.1'
xspress3 set-run-mode 0 scope-mode
xspress3 set-timing 0 -1 ttl-veto
xspress3 set-timing 0 0 itfg


xspress3 setup-clocks 0 -1 no-dither
close-all

xspress3 set-chan-cont 0 -1 shift-eng 2
xspress3 set-reset-det 0 -1 sep 3 diff-thres -2550 data-delay 45 sum2 diff -1000 hold-off 10
xspress3 set-reset-corr 0 0 106 tail-sub binary from-local-file 'reset_tail/chan.c00.d32' req-thres 65535 extend 100

xspress3 set-glitch 0 -1

xspress3 set-trigger-b 0 0 45 22 62 3 3 70 12 8 0 4 ave2 enb-cfd enb-otd end-div-2
xspress3 set-trigger-b 0 1 51 26 75 3 3 66 6 3 0 3 ave2 enb-cfd enb-otd end-div-2

xspress3 set-trigger-c 0 0 13 6 16 11 5 9 ave8
xspress3 set-trigger-c 0 1 16 8 16 6 5 10 ave8

xspress3 set-ringing 0 0 0 3 0 3
xspress3 set-servo 0 -1 div-64k stretch 32 pre-gap 15
xspress3 set-servo2 0 -1 otd-servo
xspress3 load-event-tail 0 0 binary from-local-file "event_tail/ch_00.dat"
xspress3 load-servo-tail 0 0 0 binary from-local-file "event_tail/servo_ch_00.dat"
xspress3 load-event-lead 0 0 binary from-local-file "event_tail/lead_ch_00.dat"
xspress3 set-scaling 0 0 0.48954

xspress3 adc-board set-gain 0 0 1 3 7
xspress3 adc-board set-offset 0 0 1 34963





xspress3 format-run 0 -1 aux1-none
set-func "xsp_path" "xspress3 open-mca 0"
set-func "scp_path" "xspress3 scope open 0"
set-func "scal_path" "xspress3 open-scalers 0"
set-func "ny" "unif-get-ny %xsp_path"