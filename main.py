import asyncio

from semantic_kernel import Kernel


async def main():
    kernel = Kernel()
    print(f"Semantic Kernel initialized: {kernel}")
    print("Hello from azure-language-test!")


if __name__ == "__main__":
    asyncio.run(main())
