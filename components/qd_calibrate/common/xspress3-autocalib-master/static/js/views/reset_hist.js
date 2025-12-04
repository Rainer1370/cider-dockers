define(['marionette',
        'models/reset_hist',
        'utils',
        'jquery',
        'jquery.flot',
        'jquery.flot.resize',
        'jquery.flot.axislabels',
], function(Marionette, ResetHist, utils, $) {
       

  return Marionette.ItemView.extend({
      template: _.template('<figure></figure><figcaption></figcaption>'),
                                    
      initialize: function(options) {
          this.hist = new ResetHist()
          this._ready = this.hist.fetch()
      },


      
      onDomRefresh: function() {
          this.$el.find('figure').height(300).width(450)
          this._ready.done(this.draw.bind(this)).fail(this.error.bind(this))
      },


      error: function() {
          this.$el.find('figure').html('No reset histogram available')
      },


      draw: function() {
          if (!this.hist.get('data')) return

          var ticks = []
          var data = []
          var d = this.hist.get('data')

          var numeric = function(a,b) {return a-b}

          _.each(Object.keys(d).sort(numeric), function(k,i) {
              ticks.push([i, k])
              data.push([i, d[k]])
          })

          var thresh = { lines: { show: true }, bars: { show: false }, label: 'Threshold', data: [[0, this.hist.get('thresh')], [Object.keys(d).length-1, this.hist.get('thresh')]]}

          var options = {
              grid: {
                  borderWidth: 0,
              },
              xaxis: {
                  minTickSize: 1,
                  tickDecimals: 0,
                  ticks: ticks,
                  tickLength: 0,
              },
              bars: {
                  show: true,
                  align: 'center',
                  barWidth: 0.8,
              },
              axisLabels: {
                  show: true
              },
              xaxes: [{
                  axisLabel: 't',
              }],
              yaxes: [{
                  axisLabel: 'Count',
              }],
          }

          this.plot = $.plot(this.$el.find('figure'), [data, thresh], options)
      },

        
      onDestroy: function() {
          if (this.plot) this.plot.shutdown()
      }
      
  })       
       
})