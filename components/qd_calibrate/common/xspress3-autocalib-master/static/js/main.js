require.config({
  paths: {
    underscore: 'vendor/underscore.min',
    backbone: 'vendor/backbone/backbone',
    marionette: 'vendor/backbone/backbone.marionette',
    'backbone.paginator': 'vendor/backbone/backbone.paginator',
    'backbone-validation': 'vendor/backbone/backbone-validation',
    backgrid: 'vendor/backbone/backgrid',
    'backgrid-paginator': 'vendor/backbone/backgrid-paginator',
    
    
    'jquery': 'vendor/jquery/jquery-1.9.1.min',
    'jquery.color': 'vendor/jquery/jquery.color',

    // 'jquery.flot': 'vendor/flot/jquery.flot.min',
    'jquery.flot': 'vendor/flot/jquery.flot',
    'jquery.flot.resize': 'vendor/flot/jquery.flot.resize',
    'jquery.flot.selection': 'vendor/flot/jquery.flot.selection',
    'jquery.flot.tooltip': 'vendor/flot/jquery.flot.tooltip',
    'jquery.flot.downsample': 'vendor/flot/jquery.flot.downsample',
    'jquery.flot.axislabels': 'vendor/flot/jquery.flot.axislabels',

    'jquery.editable': 'vendor/jquery/jquery.jeditable.min',

    d3: 'vendor/d3',

    plotly: 'vendor/plotly-latest.min',
    'pako-inflate': 'vendor/pako_inflate',
    untar: 'vendor/untar',

  },
    
  shim: {
    config: {
        exports: 'config',
    },

    underscore: {
        exports: '_'
    },
    

    
    //Backbone  + plugins
    backbone: {
      exports: 'Backbone',
        deps: ['jquery', 'underscore']
    },
    marionette: {
      exports: 'Backbone.Marionette',
        deps: ['backbone']
    },
    'backbone.paginator': {
      exports: 'Backbone.PagableCollection',
        deps: ['backbone']
    },

    
    backgrid: {
      exports: 'Backgrid',
        deps: ['backbone']
    },

    'backgrid-paginator': {
      exports: 'Backgrid.Extension.Paginator',
        deps: ['backgrid']
    },
    

    // jQuery
    'jquery.color': {
        deps: ['jquery'],
    },
    'jquery.editable': {
        deps: ['jquery'],
    },
    
    // Flot
    'jquery.flot': {
      deps: ['jquery'],
      exports: '$.plot'
    },
    'jquery.flot.selection': {
      deps: ['jquery.flot']
    },
    'jquery.flot.resize': {
      deps: ['jquery.flot']
    },
    'jquery.flot.tooltip': {
        deps: ['jquery.flot']
    },
    'jquery.flot.downsample': {
        deps: ['jquery.flot']
    },
    'jquery.flot.axislabels': {
        deps: ['jquery.flot']
    }
    
  },
});

require(['app'], function(app) {
  "use strict"
  app.start()
})
