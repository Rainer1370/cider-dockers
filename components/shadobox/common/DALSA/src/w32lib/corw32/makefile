#-----------------------------------------------------------------------------
# MAKEFILE               						
#					Copyright(C) Coreco Inc. 2003
#						All rights reserved.
#
# Description: 
#       CorW32 Library for Linux (Posix/Win32 compatibility layer).
#	for Intel/AMD (i386/x86_64)
#
# 		CorW32 is a shared library
#
#-----------------------------------------------------------------------------
#
# Standard dependencies.
#
DEBUGFLAGS+=-g
CC=gcc
RM=/bin/rm -f
RANLIB=ranlib
LD=ld
LDCONFIG=/sbin/ldconfig

INC_PATH = -I../include


#
# API Version control information to be embedded.
#
TARGETNAME=CorW32
LIBVERSION=1
LIBBUILDID=0

#
# Path dependency for this library.
#
CURDIR = $(shell pwd)
VPATH = $(CURDIR)

#
# Object definitions: Specific files for this library.
#
OBJS= corw32lib.o \
	dynaqueue.o \
	fileutils.o \
	iniutils.o \
	objutils.o \
	ioctlutils.o \
	csection.o \
	timeutils.o \
	ipcutils.o \
	threadutils.o \
	waitutils.o \
	archutils.o \
	guiutils.o

#
# Libraries required.
#
EXTRALIBS=-lpthread -lm -ldl -lrt

#
# Dynamic libraries need position independent code.
#
C_COMPILE_OPTIONS= $(DEBUGFLAGS) -fPIC -fhosted -Wall -Wno-parentheses -Wno-missing-braces \
	-Wno-unknown-pragmas -Wno-cast-qual -Wno-unused-function -Wno-unused-label -Wno-unused-variable 

# c++ compiler options.
CXX_COMPILE_OPTIONS= $(DEBUGFLAGS) -fPIC -fno-for-scope -fno-const-strings -Wall \
	-Wno-parentheses -Wno-missing-braces -Wno-unknown-pragmas -Wno-cast-qual \
	-Wno-unused-function -Wno-unused-label -Wno-unused-variable 

#BASE_OPTIONS= -DPOSIX_HOSTPC -DHOSTPC -D__USE_UNIX98 -DCOR_TRACE_LIBINIT 
#
# (If SysV IPC is not available - use posix named semaphores)
# BASE_OPTIONS= -DPOSIX_HOSTPC -DHOSTPC -D__USE_UNIX98 -DUSE_POSIX_SEMAPHORES
#
BASE_OPTIONS= -DPOSIX_HOSTPC -DHOSTPC -D__USE_UNIX98

ifndef ARCH
  ARCH := $(shell uname -m | sed -e s/i.86/i386/ -e s/x86_64/x86_64/ -e s/aarch64/aarch64/ -e s/armv7.*/arm/ -e s/armv8.*/arm/ )
endif

ifeq  ($(ARCH), x86_64)
	ARCH_OPTIONS= -Dx86_64 -D_REENTRANT
else ifeq  ($(ARCH), i386)
	ARCH_OPTIONS= -Dx86_64 -D_REENTRANT
else ifeq  ($(ARCH), aarch64)
	ARCH_OPTIONS= -Daarch64 -Darm_family -D_REENTRANT
else ifeq  ($(ARCH), arm7)
	# Native arm compilation (it will pick the proper options)
	ARCH_OPTIONS= -D__arm__ -Darm_family -D_REENTRANT 
else
# Force an error
$(error	Unknown architecture ***)
endif

#
# Use the monotonic clock if it is present.
#
ifeq ($(shell if test -f /usr/include/linux/time.h; then echo exists; fi), exists)
CLOCK_MONOTONIC_PRESENT = $(shell grep CLOCK_MONOTONIC /usr/include/linux/time.h)
	ifneq ($(CLOCK_MONOTONIC_PRESENT),)
		BASE_OPTIONS += -DUSE_MONOTONIC_CLOCK
	endif
endif


.SUFFIXES: .o .c .cpp

%.o : %.c
	$(CC) -I. $(INC_PATH) $(C_COMPILE_OPTIONS) $(BASE_OPTIONS) $(TARGET_OPTIONS) $(ARCH_OPTIONS) -c $< -o $@

%.o : %.cpp
	$(CC) -I. $(INC_PATH) $(CXX_COMPILE_OPTIONS) $(BASE_OPTIONS) $(TARGET_OPTIONS) $(ARCH_OPTIONS) -c $< -o $@


#
# Define the installation paths
#
INSTALL_PREFIX	= /usr/local
BINDIR	= $(INSTALL_PREFIX)/bin
MANDIR	= $(INSTALL_PREFIX)/man
LIBDIR	= $(INSTALL_PREFIX)/lib
INCDIR	= $(INSTALL_PREFIX)/include
CNFDIR	= $(INSTALL_PREFIX)/share


LIBNAME=lib$(TARGETNAME)_$(LIBVERSION)_$(LIBBUILDID)_a
SONAME=lib$(TARGETNAME).so
SHAREDLIBLINK=$(SONAME).$(LIBVERSION)
SHAREDLIBNAME= $(SONAME).$(LIBVERSION).$(LIBBUILDID)

#
# Main target creation section.
#
all:	$(LIBNAME) $(SHAREDLIBNAME)

release:	$(SHAREDLIBNAME)

$(SHAREDLIBNAME): $(OBJS)
	$(CC) -shared -Wl,-Bsymbolic -Wl,-allow-shlib-undefined -Wl,-soname,$(SONAME).$(LIBVERSION) $(LINK_OPTIONS) -o $(SHAREDLIBNAME) $(OBJS) $(EXTRALIBS)


$(LIBNAME): $(OBJS)
	$(LD) -r $^ -o $@

clean: distclean
	-$(RM) $(OBJS) *~ *.bak

distclean: 
	-$(RM) $(SHAREDLIBNAME)
	-$(RM) $(LIBNAME)

relink:
	-$(RM) $(SHAREDLIBNAME)

install: all
	cp $(SHAREDLIBNAME) $(LIBDIR)/$(SHAREDLIBNAME)
	-$(RM) $(LIBDIR)/$(SHAREDLIBLINK)
	ln -s $(LIBDIR)/$(SHAREDLIBNAME) $(LIBDIR)/$(SHAREDLIBLINK)
	-$(LDCONFIG) -l $(LIBDIR)/$(SHAREDLIBNAME)
	-$(RM) $(LIBDIR)/$(SONAME)
	ln -s $(LIBDIR)/$(SHAREDLIBLINK) $(LIBDIR)/$(SONAME)





