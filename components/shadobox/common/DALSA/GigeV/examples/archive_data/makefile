CC= gcc
# IROOT directory based on installed distribution tree (not archive/development tree). 
# IROOT=../..
IROOT=/usr/dalsa/GigeV

#
# Get the configured include defs file.
# (It gets installed to the distribution tree).
ifeq ($(shell if test -e archdefs.mk; then echo exists; fi), exists)
	include archdefs.mk
else
 # Force an error
 $(error	archdefs.mk file not found. It gets configured on installation ***)
endif

INC_PATH = -I. -I$(IROOT)/include -I$(IROOT)/examples/common $(INC_GENICAM)

                          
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


LCLLIBS=  $(COMMONLIBS) -lpthread -L/usr/local/lib -lGevApi -lCorW32

VPATH= . : ../common

%.o : %.cpp
	$(CC) -I. $(INC_PATH) $(CXX_COMPILE_OPTIONS) $(COMMON_OPTIONS) -c $< -o $@

%.o : %.c
	$(CC) -I. $(INC_PATH) $(C_COMPILE_OPTIONS) $(COMMON_OPTIONS) -c $< -o $@

OBJS1= save_data_demo.o \
	gevbuffile.o

OBJS2= restore_nano_data_demo.o \
	GevUtils.o \
	convertBayer.o \
	GevFileUtils.o \
	FileUtil_tiff.o \
	gevbuffile.o

TARGET= save_data_demo

all: $(TARGET) restore_nano_data_demo


$(TARGET) : $(OBJS1)
	$(CC) -g -o $(TARGET) $(OBJS1) $(LCLLIBS) $(GENICAM_LIBS) -L$(ARCHLIBDIR) -lstdc++

restore_nano_data_demo : $(OBJS2)
	$(CC) -g -o restore_nano_data_demo $(OBJS2) $(LCLLIBS) $(GENICAM_LIBS) 

#restore_data_demo : $(OBJS3)
#	$(CC) -g -o restore_nano_data_demo $(OBJS2) $(LCLLIBS) $(GENICAM_LIBS) -L$(ARCHLIBDIR) -lstdc++


clean:
	rm *.o $(TARGET) restore_nano_data_demo

rtcap:
	sudo setcap CAP_SYS_NICE,CAP_SYS_RESOURCE,CAP_NET_RAW+eip $(TARGET)

