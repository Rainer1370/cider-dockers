import asyncio
import logging
from typing import Any, Coroutine, Set

import telnetlib3
from telnetlib3 import TelnetReader, TelnetWriter

logger = logging.getLogger(__name__)


class EpicsIoc:
    """
    CLass for interfacing with an EPICS IOC through telnet.
    """

    HOST = "localhost"
    PROMPT = ">"
    TIMEOUT = 0.1

    def __init__(self, prefix: str, port: int) -> None:
        self.port = port
        self.prefix = prefix

    async def check_connection(self) -> bool:
        """
        Check if the telnet connection is working.
        :return: Returns True if the IOC is running, False otherwise.
        """
        try:
            reader, writer = await telnetlib3.open_connection(self.HOST, self.port)
            writer.close()
            return True
        except ConnectionRefusedError:
            return False
        except Exception as e:
            print(e)
            return False

    async def send(self, command: str) -> str:
        """
        Send a command to the IOC through telnet.
        :param command: Commands to send to the IOC
        :return: The response from the IOC or telnet
        """
        reader, writer = await telnetlib3.open_connection(self.HOST, self.port)

        # Allow type hints to be seen for these variables
        assert isinstance(reader, TelnetReader)
        assert isinstance(writer, TelnetWriter)

        # Clear the buffer
        await self.clear_buffer(reader)

        # Make sure the command has a newline
        if command.endswith("\n") is False:
            command += "\n"

        writer.write(command)
        await writer.drain()

        response = await self._read_response(reader)

        writer.close()
        reader.feed_eof()
        return response

    async def _read_response(self, reader: TelnetReader) -> str:
        """
        Read the response until the IOC is done--when it sends the prompt.
        This will read data in chunks to avoid the buffer overflow limit.
        This is mostly used for reading multi-line responses, like the list of PVs.

        :param reader: The reader object to read from
        :return: The response from the IOC
        """

        responses = []
        while True:
            try:
                chunk = await asyncio.wait_for(reader.readline(), timeout=self.TIMEOUT)
                responses.append(chunk)

                # This seems to happen with get_pv("apx1:spii:HomeLink")
                # but not with get_pv("DMC01:A")
                protocol_rejected = "protocol rejected" in chunk
                if protocol_rejected:
                    raise ConnectionError("Protocol rejected by IOC.")

                # This seems to happen with get_pv() for the motion dockers.
                # Maybe because of sigpipe error?
                has_no_response = "" == chunk
                if has_no_response:
                    raise ConnectionError("IOC responded with an empty string")

                # The IOC is done when it sends the prompt
                if self.PROMPT in chunk:
                    break

            except asyncio.TimeoutError:
                logger.error("Timeout while waiting for response from IOC.")
                break

        return "".join(responses)

    async def clear_buffer(self, reader: TelnetReader) -> None:
        """
        Clear the buffer. Usually used before sending a command to the IOC, so that we
        only get the command's response, and not everything before it. The IOC
        occasionally sends data without being prompted, such as when it updates
        autosave, so this can be necessary.
        :param reader: The reader object to read from
        """
        try:
            await asyncio.wait_for(reader.read(), timeout=self.TIMEOUT)
        except asyncio.TimeoutError:
            logger.error("Timeout while clearing the IOC buffer.")

    async def get_all_pvs(self) -> Set[str]:
        """
        Get all the PVs in the IOC.
        :return: All the PVs in the IOC.
        """
        command = "dbl\n"
        all_pvs = await self.send(command)
        return set(all_pvs.split())

    def get_pv(self, pv: str, without_prefix: bool = False) -> Coroutine[Any, Any, str]:
        """
        Get the full PV name.
        """
        if without_prefix:
            command = f"dbgf {pv}\n"
        else:
            command = f"dbgf {self.prefix}{pv}\n"

        return self.send(command)
