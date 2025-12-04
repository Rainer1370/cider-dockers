CC= gcc
# IROOT directory based on installed distribution tree (not archive/development tree). 
# IROOT=../..
IROOT=/usr/dalsa/GigeV

INC_PATH = -I. -I$(IROOT)/include -I$(IROOT)/examples/common
                          
DEBUGFLAGS = -g 

CXX_COMPILE_OPTIONS = -c $(DEBUGFLAGS) -DPOSIX_HOSTPC -D_REENTRANT -fno-for-scope \
			-Wall -Wno-parentheses -Wno-missing-braces -Wno-unused-but-set-variable \
			-Wno-unknown-pragmas -Wno-cast-qual -Wno-unused-function -Wno-unused-label

C_COMPILE_OPTIONS= $(DEBUGFLAGS) -fhosted -Wall -Wno-parentheses -Wno-missing-braces \
		   	-Wno-unknown-pragmas -Wno-cast-qual -Wno-unused-function -Wno-unused-label -Wno-unused-but-set-variable


LCLLIBS=  $(COMMONLIBS) -lpthread -lXext -lX11 -L/usr/local/lib -lGevApi -lCorW32

VPATH= . : ../common

%.o : %.cpp
	$(CC) -I. $(INC_PATH) $(CXX_COMPILE_OPTIONS) $(COMMON_OPTIONS) -c $< -o $@

%.o : %.c
	$(CC) -I. $(INC_PATH) $(C_COMPILE_OPTIONS) $(COMMON_OPTIONS) -c $< -o $@

ACTION_CMD_OBJS= ActionCmd.o

NANO_TRIGGER_OBJS= nano_trigger_demo.o \
      GevUtils.o \
      convertBayer.o \
      X_Display_utils.o

TARGET= nano_trigger_demo

all: action_cmd_demo $(TARGET)

$(TARGET) : $(NANO_TRIGGER_OBJS)
	$(CC) -g -o $(TARGET) $(NANO_TRIGGER_OBJS) $(LCLLIBS)


action_cmd_demo : $(ACTION_CMD_OBJS)
	$(CC) -g -o action_cmd_demo $(ACTION_CMD_OBJS)

clean:
	rm *.o action_cmd_demo $(TARGET) 

rtcap:
	sudo setcap CAP_SYS_NICE,CAP_SYS_RESOURCE,CAP_NET_RAW+eip $(TARGET)


