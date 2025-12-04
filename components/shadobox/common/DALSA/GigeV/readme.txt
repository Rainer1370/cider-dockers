Release Notes for GigE-V Framework for Linux 
Version 2.30.0.0200

For information on installation, hardware and software requirements, and 
complete API documentation, refer to the GigE-V Framework for Linux 
Programmer's Manual available with the SDK download on the Teledyne DALSA 
website at: 

https://www.teledynedalsa.com/en/support/downloads-center/software-development-kits/132/

What's New?
-----------
This release adds integration with real-time scheduling capabilities, better support 
in the example programs for BiColor and RGB packed pixel formats, additional example
programs, and various fixes required since the last release.
In addition, the gstreamer source plugin (tdgigevsrc) is now provided with this 
package.
(See history details below).

Supported Hardware Platforms
---------------------------- 
 x86    : Intel/AMD 32-bit and 64-bit CPUs
 ARM7hf : 32-bit ARM7 with hard-float (hardware floating point)
 ARMsf  : 32-bit ARM with soft-float (software emulated floating point)
 aarch64: 64-bit ARM 

System Requirements
-------------------
 - Linux OS support for Gigabit NIC hardware (kernel 2.6.24 and later)
 - Support for PF_PACKET with RX_RING capability recommended for best 
    performance (usually available with the Wireshark application and/or 
    the libpcap package which is widely installed by default).
 - libcap-dev package is required to use Linux "capabilities" when running 
   as "root" is not desired.
 - libx11-dev / libxext-dev packages are required for using the X11 display 
   window in the example programs.
 - libglade2-dev package is required for building and using the 
   GigE Vision Device Status tool (which uses gtk).
 - Access to udp ports in the range between 39999 and 50000 is required. Ports 
   can (usually) be opened with "sudo ufw allow 39999:50000/udp".



V2.00.0.0108
------------
Base release

V2.01.0.0120
------------
Release : Highlights 
	- Optimized TurboDrive support for Intel/AMD (automatically enabled).
	- Basic TurboDrive support for ARM.
	- Support for BiColor pixel format.
	- Zipped XML files are now deflated using Public Domain code from "miniz.c"
	  rather than relying on the target system to have "gunzip" installed.
	- X11 display function in example programs no longer relies on a specific named
	  font being present.
	- X11 display function in example programs now handles images that are much
	  larger than the desktop,

V2.02.0.0132
------------
Release : Highlights 
	- Fixes for delivery of frames in order of their frame id. (GigeVision Block ID).
	- Fixes for TurboDrive decoding error for 8bit Bayer data.
	- Adds SSE3 support for unpacking mono10Packed/mono12Packed.
	- Adds aarch64 and 32-bit armv8.

V2.10.0.0157 
------------
Updated:
	- Updated GEV_BUFFER_OBJECT structure (for planned GigeVision standard update - to come)
	   - "id" field (Frame block id) is now 64 bits.
	   - added "filename" field to support "file" payloads
	   - added "chunk_data" pointer to ease access to metadata (chunk data).

Added/Modified:
	- Add lsgev tool to list GigeVision devices on the command line (no GUI).
	- Changed camera open functionality to automatically set up GenICam XML feature access.
	- Added "manual_xml_handling" control to GEVLIB_CONFIG_OPTION to disable automatic setup
	  of the GenICam XML feature access should an application not need the default handling.
	- Add option to save image as a tiff file in some demos.
	- Added the genicam_chunk_demo to demonstrate access to  the GenApi::ChunkAdapter 
	- Added support for Chunk (metadata) payloads using SFNC Chunk category feature names.
	- Added "frame" functions to replace "image" functions for new code (metadata is external
	  to the image but is part of the frame payload.)
	- Added handling of Bayer "Packed" pixel formats.
	- Added Bayer to RGB conversion to example programs. (Bayer8 to RGB8, Bayer16 to RGB16, 
	  Bayer16 to RGB8 (for display)).
	- Added a "passthru" mode that disables automatic unpacking of packed pixel formats
	  and automatic decoding of TurboDrive compressed data sets for more compact archiving.
	- Changed example programs to handle possibly undisplayable image data from "passthru" mode.
	- Added "archive_data" demos to save and restore frame sequences to disk in new ".gevbuf" 
	  file format which supports frame containers holding image data (all formats) and 
	  metadata (if enabled). Genie-Nano metadata layout is hardcoded for now until a more 
	  generic version is ready.
	- Added "genie_nano_actioncmd_demo" to demonstrate ACTION_CMD usage.

	New Functions
	   GevInitializeTransfer   - sets up a "frame" transfer to buffers of known size.
	   GevGetPayloadParameters - gets the "payload_size" feature value and the data format.

	Renamed Functions (previous ones still exist / are aliased).
 	      "previous function"      --->   "new function"
	   GevFreeImageTransfer        ---> GevFreeTransfer
	   GevStartImageTransfer       ---> GevStartTransfer
	   GevStopImageTransfer        ---> GevStopTransfer
	   GevAbortImageTransfer       ---> GevAbortTransfer
	   GevWaitForNextImage         ---> GevWaitForNextFrame
	   GetGetNextImage             ---> GevGetNextFrame
	   GevReleaseImage             ---> GevReleaseFrame
	   GevReleaseImageBuffer       ---> GevReleaseFrameBuffer
	   GevQueryImagetransferStatus ---> GevQueryTransferStatus

Fixes :
	- Fixed race condition in transfer Init/Free that could leak resources.
	- Fixed race condition in Stop/Abort processing that could leave feature tree locked.
	- Fixed packet size (MTU) optimization code to remove repeated open/close of stream channel.
	- Fixed packet resend processing.
	- Fixed an issue with sign extension on packet boundaries during unpacking of 
	  Mono10Packed/Mono12Packed pixels.
	- Fixed usage of pthreads / scheduling attributes internally so that SCHED_RR or SCHED_FIFO
	  can be selected by applications programs and actually work as expected.
	- 3rd Pary camera access now works (as long as a Teledyne camera is also present).



V2.20.0.0182 
------------
 Fixed : 
	- A Start/Abort/Start sequence in a very short time (500 usecs) caused problems with TLParamsLocked/Unlocked.
	  Now able to abort safely (and quickly) without interlocking the XML node map.
 	- Calling GevCloseCamera before GevFreeTransfer caused a race condition with the freeing of the XML node map.
 	  This is now fixed and forgetting to free the transfer before closing the camera does not cause issues.
	- If the “AcquisitionAbort” feature is not present (it is not mandatory) then use the mandatory 
	  “AcquisitionStop” feature instead – but have the receive thread handle it like an abort.
	- Changing the "StreamingPacketSize" from its default value sometimes resulted in a 32 bytes offset 
	  on the first line. This is now fixed.
	- Multiple cameras used in separate applications did not always get unique ports assigned. This is now fixed.
	- GigeDeviceStatus tool makefile will not be called if libGlade is not installed. A message will be displayed
	  but no error will be generated.
	- Uninstall will no longer remove libCorW32 if it detects that SaperaLT is also installed.

 Added/Modified:
	- Added event demo (for asynchronous EVENT_CMD messages)
	- Added simple_demo (outputs frame reception information but has no image display)
	- Added multicast_demo (master/receiver operation on a multicast image stream)
	- Added a python wrapper (based on ctypes) with a simple python demo.
	- Added support for GigeVision v2.1 (mainly EID fixes) 
	- Nano-5G tested with Intel X550T NIC. 
	- Modified some compiler optimization settings (for ARM) for added performance.
	- Added TurboDrive v2.0 support
	- Added support for pixel formats used by our 3D cameras
		fmt_PFNC_Coord3D_C16	
		fmt_PFNC_Coord3D_AC16
		fmtCoord3D_CR16
		fmtCoord3D_ACR016 	 	
	- Modified the PACKETRESEND request mechanism for better streaming thread performance.
	- Added a mechanism to the heartbeat "keepalive" process to alleviate thread CPU starvation in situations with 
	  saturated packet flow combined with saturated CPU processing load.
	- Static register definitions for Calibir (mainly for environments without GenICam support)
	- Added a "Silent" install mode for re-packagers. Set environment variable TDY_INSTALL_MODE to "Silent" to
	  suppress the license display and acceptance interaction. (i.e. "TDY_INSTALL_MODE=Silent ./corinstall" )
	- Added more logging at "TRACE" level.
	- Added error return GEVLIB_ERROR_NO_CAMERA if camera disconnects while waiting for frames.


V2.30.0.0200 
------------
 Fixed:
   - Typo in python examples ctypes wrapper (pygigev.py) that limited support to a single camera.
   - Makefile for gstreamer plugin (multiple architecture logic was wrong)
   - API version reporting was incorrect. API loader can now find it properly (API loader/plugin wrapper)
   - Fixed internal frame fifo issue which could deliver an incomplete frame as complete.
   - Fixed handling of packets from linescan cameras with very slow line rate.
     (The break in packet reception was interpreted as a failure in frame recepton requiring a "flush to trailer")
   - Faster detection of cable disconnect.
   - Python example (grabImage) can now handle color images when displaying.
   - genicam_chunk_demo crash on aarch64 when setting up list of items in the chunk adapter.
   - restore_nano_data_demo can now use very large gevbuf files 
   - Blockid wraparound detection in simple_demo was not correct.
   - Fixed last line handling in the simple 2x2 bayer to rgb converter.
   - Fixed compiler warnings for miniz.c
 
 Added/Modified:
   - Adjust GevGetPixelComponentCount for 3D data samples (pixels) 
   - LEGACY_XML_FIXUP_SUPPORT is now always enabled (work-around for malformed XML files from older XRay panels)
   - Removal of pthread_yield function (deprecated in glibc 2.34).
   - Packet resend "flush to trailer" mechanism adjusted to catch more  potential dropped frames.
   - Added gstreamer source plugin to package (tdgigevsrc self extracting installer) 
   - Adjusted gev_nettweak to disable/re-enable interface so settings update properly.
   - Added "make rtcap" target to example makefiles to assist with setting "capabilities" for realtime performnce.
   - Add bayer_rgb_demo (multi-threaded bayer to rgb conversion with a thread pool)>
   - Remove dependency on X11 libraries removed from simple_demo
   - Add raw_save_demo 
   - Better handling of when packet resend is disabled (max resends set to 0)
   - Better handling of RGB8Packed (24-bit) images for display/saving (example code)
   - Better handling of BiColor format images for display/saving (example code)
   - Added fallback to using rtkit if permissions for realtime thread operations are missing 
   - Added "gev_rtkit_config" script to control rtkit fallback if default config is not enough.
 
