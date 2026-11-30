using System;
using System.IO;
using System.Runtime.InteropServices;

namespace Srsi
{
    public static class OpenSslAes
    {
        private const string Library = @"__LIBCRYPTO_PATH__";
        private const int BlockSize = 16;

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern IntPtr EVP_CIPHER_CTX_new();

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern void EVP_CIPHER_CTX_free(IntPtr context);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern IntPtr EVP_aes_128_ecb();

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern int EVP_CipherInit_ex(IntPtr context, IntPtr cipher, IntPtr engine,
            byte[] key, IntPtr iv, int encrypt);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern int EVP_CipherUpdate(IntPtr context, [Out] byte[] output,
            out int written, byte[] input, int length);

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern int EVP_CipherFinal_ex(IntPtr context, [Out] byte[] output, out int written);

        public static void Transform(string keyPath, string inputPath, string outputPath, bool encrypt)
        {
            byte[] encoded = File.ReadAllBytes(keyPath);
            byte[] key = new byte[BlockSize];
            byte[] input = null;
            byte[] output = null;
            byte[] lastBlock = new byte[BlockSize];
            IntPtr context = IntPtr.Zero;
            try
            {
                if (encoded.Length != BlockSize * 2)
                    throw new InvalidDataException("Expected 32 ASCII hexadecimal digits.");
                for (int index = 0; index < key.Length; index++)
                    key[index] = (byte)((HexDigit(encoded[2 * index]) << 4) | HexDigit(encoded[2 * index + 1]));

                input = File.ReadAllBytes(inputPath);
                output = new byte[checked(input.Length + BlockSize)];
                context = EVP_CIPHER_CTX_new();
                if (context == IntPtr.Zero)
                    throw new InvalidOperationException("OpenSSL could not allocate an EVP context.");
                if (EVP_CipherInit_ex(context, EVP_aes_128_ecb(), IntPtr.Zero, key, IntPtr.Zero, encrypt ? 1 : 0) != 1)
                    throw new InvalidOperationException("OpenSSL could not initialize AES-128-ECB.");
                int written;
                if (EVP_CipherUpdate(context, output, out written, input, input.Length) != 1)
                    throw new InvalidOperationException("OpenSSL EVP update failed.");
                int finalBytes;
                if (EVP_CipherFinal_ex(context, lastBlock, out finalBytes) != 1)
                    throw new InvalidOperationException("OpenSSL EVP finalization failed.");

                using (FileStream file = new FileStream(outputPath, FileMode.CreateNew, FileAccess.Write))
                {
                    file.Write(output, 0, written);
                    file.Write(lastBlock, 0, finalBytes);
                }
            }
            finally
            {
                if (context != IntPtr.Zero)
                    EVP_CIPHER_CTX_free(context);
                Array.Clear(encoded, 0, encoded.Length);
                Array.Clear(key, 0, key.Length);
                Array.Clear(lastBlock, 0, lastBlock.Length);
                if (input != null)
                    Array.Clear(input, 0, input.Length);
                if (output != null)
                    Array.Clear(output, 0, output.Length);
            }
        }

        private static int HexDigit(byte value)
        {
            if (value >= '0' && value <= '9')
                return value - '0';
            if (value >= 'a' && value <= 'f')
                return value - 'a' + 10;
            if (value >= 'A' && value <= 'F')
                return value - 'A' + 10;
            throw new InvalidDataException("Invalid hexadecimal session key encoding.");
        }
    }
}
