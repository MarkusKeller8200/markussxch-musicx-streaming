"""Loopback-published bridge to the isolated sender. No configurable destinations."""
import asyncio


async def copy(reader, writer):
    while data := await reader.read(16384):
        writer.write(data)
        await asyncio.wait_for(writer.drain(),10)
    writer.write_eof()


async def forward(reader, writer):
    remote = None
    try:
        upstream, remote = await asyncio.wait_for(asyncio.open_connection("sender",8091),4)
        # A DJ may stop writing after submitting the last frame. Preserve the
        # reverse side until the sender closes, including any error response.
        upload = asyncio.create_task(copy(reader,remote))
        try:
            await copy(upstream,writer)
        finally:
            upload.cancel()
            await asyncio.gather(upload,return_exceptions=True)
    except (OSError,asyncio.TimeoutError):
        pass
    finally:
        if remote is not None:
            remote.close()
        writer.close()


async def main():
    async with await asyncio.start_server(forward,"0.0.0.0",8091) as server:
        await server.serve_forever()


if __name__=="__main__":
    asyncio.run(main())
