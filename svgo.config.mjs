// README の図を軽くする設定。CSS アニメーション・clipPath・mask・埋め込みフォントを壊さないよう、
// id の付け替えやスタイルの書き換えはしない。
export default {
  multipass: true,
  floatPrecision: 2,
  plugins: [
    {
      name: "preset-default",
      params: {
        overrides: {
          cleanupIds: false,
          inlineStyles: false,
          minifyStyles: false,
          mergePaths: false,
          convertShapeToPath: false,
          removeUnknownsAndDefaults: false,
          removeHiddenElems: false,
          removeDesc: false,
          removeTitle: false,
          collapseGroups: false,
          moveElemsAttrsToGroup: false,
          moveGroupAttrsToElems: false,
          convertTransform: false,
          removeViewBox: false, // width="100%" で縮めるのに必要
        },
      },
    },
  ],
};
