CC= gcc
# IROOT directory based on installed distribution tree (not archive/development tree). 
# IROOT=../..
IROOT=/usr/dalsa/GigeV

INC_PATH = -I. -I$(IROOT)/include -I$(IROOT)/examples/common
                          
DEBUGFLAGS = -g 

#
# Conditional definitions for the common demo files
# (They depend on libraries installed in the system).
#
include ../common/commondefs.mk

CXX_COMPILE_OPTIONS = -c $(DEBUGFLAGS) -Ofast -DPOSIX_HOSTPC -D_REENTRANT -fno-for-scope \
			-Wall -Wno-parentheses -Wno-missing-braces -Wno-unused-but-set-variable \
			-Wno-unknown-pragmas -Wno-cast-qual -Wno-unused-function -Wno-unused-label

C_COMPILE_OPTIONS= $(DEBUGFLAGS) -Ofast -fhosted -Wall -Wno-parentheses -Wno-missing-braces \
		   	-Wno-unknown-pragmas -Wno-cast-qual -Wno-unused-function -Wno-unused-label -Wno-unused-but-set-variable


LCLLIBS=  $(COMMONLIBS) -lpthread -lXext -lX11 -L/usr/local/lib -lGevApi -lCorW32

VPATH= . : ../common

%.o : %.cpp
	$(CC) -I. $(INC_PATH) $(CXX_COMPILE_OPTIONS) $(COMMON_OPTIONS) -c $< -o $@

%.o : %.c
	$(CC) -I. $(INC_PATH) $(C_COMPILE_OPTIONS) $(COMMON_OPTIONS) -c $< -o $@

TARGET= bayer_rgb_demo

OBJS= bayer_rgb_demo.o \
      GevUtils.o \
      convertBayer.o \
      thpool.o \
      GevFileUtils.o \
      FileUtil_tiff.o \
      X_Display_utils.o

$(TARGET) : $(OBJS)
	$(CC) -g -o $(TARGET) $(OBJS) $(LCLLIBS)

clean:
	rm *.o $(TARGET) 

rtcap:
	sudo setcap CAP_SYS_NICE,CAP_SYS_RESOURCE,CAP_NET_RAW+eip $(TARGET)

